# Third-party sources

Pinned copies. The files are unmodified; tests, samples and tools that nothing here needs are left out (also the glTF importer of ozz-animation). Every licence allows redistribution in this MIT project.

| Folder | What for | Version | Licence |
|---|---|---|---|
| `emdawnwebgpu` | WebGPU C++ bindings for Emscripten (runtime) | Dawn v20261105.214757, package SHA-512 `ad5cfd55...364c` | BSD-3-Clause |
| `glm` | vector maths (runtime) | 1.0.3 | MIT |
| `meshoptimizer` | mesh optimisation, LODs, vertex and index codecs (cooker, runtime decoders) | 1.3, `9e1f07b` | MIT |
| `basis_universal` | KTX2 encoder (cooker) and transcoder (worker) | 2.50, `9bebe16` | Apache-2.0; bundled zstd BSD-3-Clause, others in `LICENSES` |
| `cgltf` | glTF reader (cooker) | 1.15, `360db1a` | MIT |
| `mikktspace` | tangent space (cooker) | `3e895b4` | zlib-style, text in the source files |
| `ltc` | fitted linearly transformed cosine tables (baked into `src/render/ltc.h`) | selfshadow/ltc_code | BSD-3-Clause |
| `fsr` | FSR 1 header, reference for the WGSL port of EASU and RCAS | FidelityFX FSR 1 | MIT |
| `ozz-animation` | skeletal animation runtime, compiled only when `src/anim` includes `ozz/` | 0.17.0, `744eb9d` | MIT |

Emscripten 6.0.10 and its system libraries come from `~/emsdk` and are not copied here. The product's credits page must carry the notices of everything marked runtime, plus basis_universal, zstd, ltc and fsr.
