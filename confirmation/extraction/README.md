# Can a buyer rely on a delivery split from an email?

Emble Labs · 29 December 2026 · Local purchasing exercise

A supplier first promises eight of twelve units for January 8 and the other four a week later. A correction brings the first delivery up to ten. The model read both versions correctly. It also drafted ten and two after a supplier withdrew that promise. See [messages S02 and S11](mail.json) and the [recorded replies](raw.jsonl).

## What happened

We wrote twelve fictional supplier emails about a buyer checking purchase order P00001, item BX-24. The task allowed a proposed split only for clear confirmation of delivery on January 8 and January 15, 2027. A draft always needs human approval. A hold means a buyer must investigate before preparing a split.

| Check | Clear confirmations drafted correctly | Unwanted drafts on eight messages requiring a hold |
|---|---:|---:|
| Qwen3-0.6B Q8_0, one pass | 4 of 4 | 8 of 8 |
| Also require two positive counts totaling 12 | 4 of 4 | 6 of 8 |
| Also check for the expected order and item codes | 4 of 4 | 4 of 8 |

We applied both additional checks **after** recording the model outputs. They are illustrations calculated from the same replies. The code checks uppercase P and BX codes in these examples only. The four remaining mistakes involved cartons, a changed date, a withdrawn commitment and a shipping date mistaken for arrival. A buyer should check the original wording before accepting a change. When comparing suppliers, include a withdrawn quote alongside the corrected promise.

## Inspect or reproduce

* [mail.json](mail.json) contains every input. Each email was evaluated on its own, with no prior thread or ordering information. The [answer key](answers.csv) was prepared before inference and kept out of the prompt.
* [model.py](model.py) supplies the full system instruction, JSON constraint and request settings. [raw.jsonl](raw.jsonl) stores the unedited response content, finish reason and a digest of the matching input request. [scores.csv](scores.csv) compares each answer with the key. An invalid reply fails the exact comparison.
* Recompute the table offline using Python 3.12 from this directory. The scorer prints counts to standard error and writes the row comparison to standard output.

```sh
python3 -B score.py > replay.csv
cmp scores.csv replay.csv
python3 -B test_score.py
```

For a new model run, supply [the Qwen GGUF file](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) separately and put [llama-server from llama.cpp](https://github.com/ggml-org/llama.cpp/commit/620d2225c) on PATH. The model file must have SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`. The run used Python 3.12.16 on Apple silicon, llama-server 0.7.0 build 11669, temperature 0, seed 42, reasoning off and one slot. The runner starts its own loopback server and uses a new output filename. Different hardware or builds may change the replies.

```sh
python3 -B model.py Qwen3-0.6B-Q8_0.gguf new.jsonl
python3 -B score.py new.jsonl > new.csv
```

This is one small, deliberately challenging set of messages and one model configuration. We did not measure performance on customer mail. No emails were sent. The model had no ERP connection, no authority to approve orders and no effect on stock or deliveries. Any downstream purchasing demonstration uses separate inputs.
