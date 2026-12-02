"""Brain worker for the Part 7b runner (preregistration sections 2, 5).

This is the premise-check worker (work/p7b_worker.py) promoted into the
repo, with one addition: the start message may carry a lesion
(`lesion_flywire_ids`, FlyWire root IDs to block_output before any
drive is added, exactly as the P7 premise check applied it). With no
lesion the code path is identical to the premise-check worker, so an
intact episode reproduces the premise-check machinery exactly.

One frozen Brain, one persistent Network, sugar right GRNs at 200 Hz
and JON-all at 150 Hz added once at build, zero-duration compile
warmup with all drives active before the episode clock, per-chunk
counts replies. The sugar drive is toggled per chunk by the driver,
exactly like the JON drive, because the walk/halt loop gates sugar
on the food-contact event.

Protocol (JSON lines, same shape as first_loop/protocol.py):
  start: {"type": "start", "seed":, "sugar_rate_hz":,
          "jon_rate_hz":, "train_out": <path or null>,
          "lesion_id": <name or null>,
          "lesion_flywire_ids": [<FlyWire root IDs>]}
  chunk: {"type": "chunk", "chunk": k, "duration_ms": 100,
          "jon_on": bool, "sugar_on": bool}
  end:   {"type": "end"} -> {"type": "bye", "spikes": n,
          "spike_table_sha256": <canonical hash or null>}

On "end" the worker canonicalises the full spike table exactly as
the Part 2b probes do ((FlyWire root ID, time) sorted by (time, root
ID); SHA-256 over the int64 ID bytes followed by the float64 time
bytes), reports its hash, and writes the table to train_out as .npz
when asked, so the driver can re-hash it independently.

Runs in the brain env, spawned by the Part 7b runner (run_7b.py).
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from brian2 import Hz, Network, ms

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "src" / "first_loop"))

import protocol  # noqa: E402
from brain_model.brain.model import Brain  # noqa: E402
from brain_model.data.loader import load_connectome, load_populations  # noqa: E402

DATA_DIR = REPO / "data"
ID_SETS = REPO / "data" / "neuron_sets"
READOUTS = ("adn1", "adn2_left", "abn1", "jon_all", "sugar_grn_right")


def log(*args):
    print(*args, file=sys.stderr, flush=True)


def send(message):
    sys.stdout.write(protocol.dumps_line(message))
    sys.stdout.flush()


def _hash_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Worker:
    def __init__(self):
        self.data = None
        self.pops = None
        self.ids_of = None
        self.brain = None
        self.net = None
        self.sugar_drives = []
        self.jon_drives = []
        self.elapsed_ms = 0
        self.train_out = None
        self.lesion_id = None
        self.lesion_flywire_ids = []
        self.n_zeroed = 0

    def start(self, message):
        t0 = time.time()
        self.data = load_connectome(DATA_DIR)
        self.pops = load_populations(ID_SETS, self.data)
        self.ids_of = {name: [int(x) for x in self.data.ids[idx]]
                       for name, idx in self.pops.items()}
        brain = Brain(self.data, seed=int(message["seed"]))
        brain.build()
        # Lesion, if any: block_output on the named FlyWire IDs after
        # the build and before any drive is added, exactly as the P7
        # premise check applied it. The value "L-aDN" is resolved here
        # from the loaded populations (aDN1 + aDN2-left); a list is
        # used as given (the frozen matched-control sets). With no
        # lesion this step is skipped and the path is identical to
        # the premise-check worker.
        lesion_ids = message.get("lesion_flywire_ids") or []
        if lesion_ids == "L-aDN":
            lesion_ids = (self.ids_of["adn1"]
                          + self.ids_of["adn2_left"])
        lesion_ids = [int(x) for x in lesion_ids]
        self.lesion_id = message.get("lesion_id")
        if lesion_ids:
            self.n_zeroed = int(brain.block_output(lesion_ids))
        self.lesion_flywire_ids = lesion_ids
        self.sugar_drives = brain.add_drive(
            self.ids_of["sugar_grn_right"],
            float(message["sugar_rate_hz"]) * Hz)
        self.jon_drives = brain.add_drive(
            self.ids_of["jon_all"], float(message["jon_rate_hz"]) * Hz)
        self.brain = brain
        self.net = Network(brain.neurons, brain.synapses, brain.monitor,
                           *brain._drives)
        for d in self.sugar_drives + self.jon_drives:
            d.active = True
        self.net.run(0 * ms)
        for d in self.sugar_drives + self.jon_drives:
            d.active = False
        self.train_out = message.get("train_out")
        # Data hashes for the run manifest (section 12 item 9): the
        # Part 1 files as verified on load, plus every neuron-set
        # artefact the populations came from.
        id_set_hashes = {}
        manifest_path = ID_SETS / "manifest.json"
        id_set_hashes["manifest.json"] = _hash_file(manifest_path)
        manifest = json.loads(manifest_path.read_text())
        for info in manifest["populations"].values():
            id_set_hashes[info["file"]] = _hash_file(ID_SETS
                                                     / info["file"])
        log(f"worker ready: build + compile warmup took "
            f"{time.time() - t0:.1f} s")
        send({"type": "ready",
              "populations": {name: int(len(idx))
                              for name, idx in self.pops.items()},
              "lesion_id": self.lesion_id,
              "lesion_flywire_ids": self.lesion_flywire_ids,
              "n_outgoing_weights_zeroed": self.n_zeroed,
              "data_hashes": dict(self.data.file_hashes),
              "id_set_hashes": id_set_hashes})

    def counts_in_window(self, t0, t1):
        idx, t = self.brain.spikes()
        sel = idx[(t >= t0) & (t < t1)]
        counts = {"total": int(len(sel))}
        for name in READOUTS:
            counts[name] = int(np.isin(sel, self.pops[name]).sum())
        counts["mn9_left"] = int((sel == self.pops["mn9"][0]).sum())
        counts["mn9_right"] = int((sel == self.pops["mn9"][1]).sum())
        return counts

    def chunk(self, message):
        if self.net is None:
            raise RuntimeError("chunk received before start")
        for d in self.jon_drives:
            d.active = bool(message["jon_on"])
        for d in self.sugar_drives:
            d.active = bool(message.get("sugar_on", False))
        duration_ms = int(message["duration_ms"])
        t0 = self.elapsed_ms / 1000.0
        self.net.run(duration_ms * ms)
        self.elapsed_ms += duration_ms
        t1 = self.elapsed_ms / 1000.0
        send({"type": "counts", "chunk": int(message["chunk"]),
              "counts": self.counts_in_window(t0, t1),
              "t0_s": t0, "t1_s": t1})

    def end(self):
        idx, t = self.brain.spikes()
        root_ids = np.asarray(self.data.ids[np.asarray(idx)],
                              dtype=np.int64)
        times = np.asarray(t, dtype=np.float64)
        order = np.lexsort((root_ids, times))
        ids_sorted, t_sorted = root_ids[order], times[order]
        digest = hashlib.sha256(ids_sorted.tobytes()
                                + t_sorted.tobytes()).hexdigest()
        if self.train_out:
            np.savez_compressed(self.train_out, root_ids=ids_sorted,
                                times_s=t_sorted)
        send({"type": "bye", "spikes": int(len(idx)),
              "spike_table_sha256": digest})


def main():
    worker = Worker()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = protocol.loads_line(line)
            if message["type"] == "start":
                worker.start(message)
            elif message["type"] == "chunk":
                worker.chunk(message)
            elif message["type"] == "end":
                worker.end()
                return 0
            else:
                raise ValueError(f"unknown message type "
                                 f"{message['type']!r}")
        except Exception as exc:
            log(f"worker error: {exc!r}")
            try:
                send({"type": "error", "message": f"{type(exc).__name__}: "
                                                  f"{exc}"})
            finally:
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
