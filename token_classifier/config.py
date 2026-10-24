"""Centralized config for the token-classifier pipeline.

Three independent token-classification heads are trained from
PlanTL-GOB-ES/RoBERTalex, one per target class (Deontic / Attribute /
DirectObject). Dataset is derived from statements/data/triples.ann plus
the companion triples.jsonl that marks each span's tier (verbatim vs
fuzzy).

Only ONE source document exists in this repo, so "split by document"
is approximated by splitting on chapter headings (CAPÍTULO I … XIV),
with a fixed seed so the three models share the same split.
"""

from pathlib import Path

# ---- paths ----------------------------------------------------------------
HERE          = Path(__file__).resolve().parent
REPO_DIR      = HERE.parent
STATEMENTS_DIR = REPO_DIR / "statements"
DOC_TXT_PATH   = STATEMENTS_DIR / "data" / "document.txt"
TRIPLES_ANN    = STATEMENTS_DIR / "data" / "triples.ann"
TRIPLES_JSONL  = STATEMENTS_DIR / "data" / "triples.jsonl"

DATA_DIR     = HERE / "data"
MODELS_DIR   = HERE / "models"
RESULTS_DIR  = HERE / "results"
DATASET_PATH = DATA_DIR / "dataset.jsonl"
SPLIT_PATH   = DATA_DIR / "split.json"
MISALIGN_LOG = DATA_DIR / "misalignments.csv"

# ---- model ----------------------------------------------------------------
BASE_MODEL = "PlanTL-GOB-ES/RoBERTalex"
MAX_LEN    = 512

# ---- labels per target ----------------------------------------------------
# Each head has exactly three labels, order fixed per the task.
TARGETS = {
    "deon": "Deontic",
    "attr": "Attribute",
    "obj":  "DirectObject",
}
LABEL_NAMES_FOR = lambda target: ["O", f"B-{TARGETS[target]}", f"I-{TARGETS[target]}"]

# ---- data split (by chapter) ---------------------------------------------
# Hand-picked so train contains ONLY annotated chapters (so every training
# sentence has a chance of positive signal), val/test are tagged chapters
# distinct from train, and the three unannotated chapters (0, I, II) stay
# OUT of the split entirely — the model is run on them at inference time
# for qualitative inspection but not scored.
#
# Verbatim-span counts (D = Deontic, A = Attribute, O = DirectObject):
#   III (D=13, A=14, O=8)   V (D=12, A=4,  O=9)   VI (D=50, A=16, O=36)
#   VII (D=6,  A=23, O=16)  VIII (D=1, A=2, O=2)  IX (D=0,  A=5,  O=1)
#   XI  (D=0,  A=7,  O=4)   XII (D=13, A=22, O=5) XIII (D=2, A=3,  O=2)
#   XIV (D=0,  A=1,  O=1)                           IV (D=5,  A=3,  O=5)
#   X   (D=1,  A=6,  O=1)
MANUAL_SPLIT = {
    "train": ["III", "V", "VI", "VII", "VIII", "IX", "XI", "XII", "XIII", "XIV"],
    "val":   ["IV"],
    "test":  ["X"],
    # chapters NOT assigned to any bucket; inference still runs on them,
    # but they're not used for training or scoring:
    "unseen": ["0", "I", "II"],
}
RANDOM_SEED  = 42   # kept for np / torch seeding; not used for the split anymore
TRAIN_RATIO  = 0.70 # legacy, unused now that MANUAL_SPLIT is set
VAL_RATIO    = 0.15
TEST_RATIO   = 0.15

# ---- spaCy ---------------------------------------------------------------
SPACY_MODEL = "es_core_news_sm"


def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
