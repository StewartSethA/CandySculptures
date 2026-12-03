# Browser visual evolution rules — v1

The original Python run and its audit are preserved. Open index.html from a static HTTPS server (or GitHub Pages). Browser downloads the pinned Transformers.js runtime and ONNX model weights on first use; no ChatGPT, account, API key, or inference server. Models are downloaded from their upstream hosts, not bundled in this repository.

## R — admissibility
Indivisible wrapped candy proxies; face-connected tree; only hot glue, no extra supports; positive-volume axis-aligned collision rejected; at least minContactMM overlap on both transverse axes; per-article budget including glue; unique geometry/material signature within a generation. All dimensions, geometry, prices, time and difficulty are estimates. Cylindrical/pouch/pop shapes are represented by boxes in this first browser renderer. Gravity, mass, joint strength, cylindrical contact and freestanding stability are not solved. The catalog contains modeled flavor/size combinations, not verified Walmart products.

## T — traversal
Fifteen editable-in-source procedural grammars; random role-compatible candy choice, axis permutations, offsets, optional details, survivor-family and part-material inheritance, additional mutation. Text prompt matches grammar names and a few synonyms only; no general language generation. Seeded generation. Limits on attempts report shortfalls rather than fabricate candidates.

## E — individual visual evaluation and collective selection
A 512x256 pixel image of two orthographic views is passed to a judge that receives neither target name, part count nor grammar. CLIP ViT-B/32 zero-shot classifier ranks a fixed vocabulary including unknown-like labels; the optional experimental SmolVLM-256M mode generates a free-form guess first. After guessing, separate deterministic fidelity comparison matches the guess to the intended family (binary, imperfect synonym handling). CLIP paired text prompts estimate recognizability, completeness and aesthetics directly from pixels. These are uncalibrated visual similarity scores, not verified human ratings or essential-feature detectors. A second image-only CLIP pass tests essential visible features associated with the blind CLIP guess (e.g., sail, hull, mast for sailboat). Completeness is the minimum of the generic and feature-pair scores. This is still uncalibrated and can miss an absent sail; it is not a reliable object detector. Individual E is the weighted mean of four criteria. Gallery sorts by this score, including losers. Survivor selection is greedy quality + minimum distance from selected set (visual guess, material type overlap, piece-count difference), not exact combinatorial optimization. Default 200 candidates x 5 iterations, 12 survivors.

## MR, MT, ME
MR permits bounded rule changes. MT updates R max parts and T detail/mutation when visual survivor completeness/recognizability is low; E proposes additional completeness weight. ME compares E proposal using a fixed same-batch audit; only accepts improved audit. R/T heuristic edits are not independently validated, and neither meta rules nor grammars evolve autonomously. Before/after rules, reasons, audit values and selected IDs are recorded and exported. Individual E can change between iterations so cross-generation scores are not strictly comparable. Preview mode generates renders only, without winners or scores.

## Model references
- https://huggingface.co/Xenova/clip-vit-base-patch32
- https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct
- https://huggingface.co/docs/transformers.js/guides/webgpu

Browser model loading, inference speed, recognition accuracy, and real-world assembly require validation. The visual judge intentionally fails visibly rather than silently falling back to family-label proxies.
