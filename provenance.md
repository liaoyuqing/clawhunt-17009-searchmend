# Provenance, Sources and Licensing

## Scope

This repository contains the SearchMend task package: a synthetic search and recommendation incident-diagnosis environment, six generated incident archives, reference recovery, hidden grading tests, mutation definitions, milestone records, one model trial and audit records.

## Sources

- All Python code, task text, contracts, reference solution, tests, mutants and generator logic were written originally for this task package.
- All incident archives are synthetic and generated deterministically by `tools/gen_archives.py` from fixed seeds. No production search logs, customer data, real user identifiers, real credentials or personal data are included or required.
- The runtime uses only the Python 3.11 standard library. The container base image is the public `python:3.11-slim` image (Python license and Debian DFSG licenses apply to the base image itself; it is not vendored).
- No third-party datasets, private code, paid assets or unlicensed content are included.

## License and Permitted Use

- Code (`*.py`, `Dockerfile`, `task.toml`) is released under the MIT License in `LICENSE`.
- Task text, documents, generated data descriptions and evidence records are released under CC0 1.0 in `DATA_LICENSE`.
- The client is granted a perpetual, worldwide, non-exclusive, royalty-free right to use, copy, modify, adapt, redistribute and otherwise exploit the deliverable for AI model training, fine-tuning, evaluation, benchmarking and derivative works, with or without attribution.
- Synthetic archives remain synthetic after any modification; anyone redistributing modified archives must not represent them as real production data.

## Traceability

- Generator: `tools/gen_archives.py`, version `1.0.0`, fixed seed `101` to `106` for six incidents, 30,000 queries per archive, window length 6 hours.
- Every file below is hashed with SHA-256. `tools/verify_provenance.py provenance.md` recomputes every digest and checks that all shipped files are listed.
- Model trial materials under `trials/trial-01/` record the real provider, model, time, session id and token usage observed during delivery. They are evidence, not reusable solution content.

## File manifest

<!-- provenance-json:start -->
{
  "files": [
    {
      "bytes": 70,
      "license": "CC0-1.0",
      "path": ".dockerignore",
      "sha256": "e5a7c87c81b74031e38d32f73eb801b2b7b80f9f7b2fb5763747f291cc707c9d",
      "source": "original-synthetic"
    },
    {
      "bytes": 19,
      "license": "CC0-1.0",
      "path": ".gitattributes",
      "sha256": "d60f352d0db1404c70afb4bb8b2ca3fd1c610572aa40720e8a0b7baa7885418c",
      "source": "original-synthetic"
    },
    {
      "bytes": 54,
      "license": "CC0-1.0",
      "path": ".gitignore",
      "sha256": "d5bc6d9b3568dc4f5560130d794d645895c0da64cda4f4a5bc886b2b351902fe",
      "source": "original-synthetic"
    },
    {
      "bytes": 896,
      "license": "CC0-1.0",
      "path": "DATA_LICENSE",
      "sha256": "6e17ab43056a49606d049fb7e51fdccb2b0829711237ccb04a29951e01b90fec",
      "source": "original-synthetic"
    },
    {
      "bytes": 888,
      "license": "MIT",
      "path": "Dockerfile",
      "sha256": "a7956cf1099e702d4cb6adfdebe0b639c168f48ef612dcee9734fcd08b80ba59",
      "source": "original-synthetic"
    },
    {
      "bytes": 556,
      "license": "CC0-1.0",
      "path": "Dockerfile.verifier",
      "sha256": "7b8376b5fdf3b00616644dec105a0973547e4773b16eb75a4190d4b69c8ce947",
      "source": "original-synthetic"
    },
    {
      "bytes": 11985,
      "license": "CC0-1.0",
      "path": "docs/CONTRACT.md",
      "sha256": "a83a83666843410fec75a33ba50ed7dd87539dc1872b12495bab9bd8aca3fda1",
      "source": "original-synthetic"
    },
    {
      "bytes": 472,
      "license": "CC0-1.0",
      "path": "evidence/audit-reference-dir.json",
      "sha256": "57b4acaaf393d00e0998e2462ae8491687117a17f826742326ed880a154b4524",
      "source": "original-synthetic"
    },
    {
      "bytes": 501,
      "license": "CC0-1.0",
      "path": "evidence/audit-reference.json",
      "sha256": "3d51cb697c362a846e8134b0b975ebea79e8162cf9e6c8946efbefcb2ddf52fe",
      "source": "original-synthetic"
    },
    {
      "bytes": 614,
      "license": "CC0-1.0",
      "path": "evidence/docker-solver-image.txt",
      "sha256": "4891f7a7da7d643390121c92d5431670b5abbdd04e1dfcb709e1e3f6a9f88c4b",
      "source": "original-synthetic"
    },
    {
      "bytes": 1045,
      "license": "CC0-1.0",
      "path": "evidence/docker-verifier.txt",
      "sha256": "427bf148aa2c978a889002cb333eada3933e889be719d9336d9743fb774e75dc",
      "source": "original-synthetic"
    },
    {
      "bytes": 2913,
      "license": "CC0-1.0",
      "path": "evidence/grade-empty.json",
      "sha256": "3e28bd3665d8a9bf064f6eae31773961a4ee1643003b77cd8fab564fb174a320",
      "source": "original-synthetic"
    },
    {
      "bytes": 3543,
      "license": "CC0-1.0",
      "path": "evidence/grade-solution.json",
      "sha256": "1e12184bdbc5965c5e3fe5faff7eaa6898d402e059e1e1a17ab356b825db6cf2",
      "source": "original-synthetic"
    },
    {
      "bytes": 325,
      "license": "CC0-1.0",
      "path": "evidence/logs/audit-empty.json",
      "sha256": "1533938840c663b1f473cd971d4ce3a49c48a85531d92a11546c3fb286e5edce",
      "source": "original-synthetic"
    },
    {
      "bytes": 501,
      "license": "CC0-1.0",
      "path": "evidence/logs/audit-solution.json",
      "sha256": "3d51cb697c362a846e8134b0b975ebea79e8162cf9e6c8946efbefcb2ddf52fe",
      "source": "original-synthetic"
    },
    {
      "bytes": 62707,
      "license": "CC0-1.0",
      "path": "evidence/logs/grade-empty.log",
      "sha256": "c8d849ff27a750b2b64818c2f77542d3dd9e6a055f70c67a1c901abe0462be53",
      "source": "original-synthetic"
    },
    {
      "bytes": 448,
      "license": "CC0-1.0",
      "path": "evidence/logs/grade-quick.log",
      "sha256": "6dea14c17cfefb5c8ab31affdfdaf453f842e2e041c9d69bc0e995323f318c0f",
      "source": "original-synthetic"
    },
    {
      "bytes": 3844,
      "license": "CC0-1.0",
      "path": "evidence/logs/grade-solution.log",
      "sha256": "086050c39bf46b6cf57bcd7a24869b53ae1a8745ee64bf09841d440f15146e38",
      "source": "original-synthetic"
    },
    {
      "bytes": 4644,
      "license": "CC0-1.0",
      "path": "instruction.md",
      "sha256": "832e119a692032c1c52b2d30a5da7a99f78e781e7f843c03a19a94f6349fb816",
      "source": "original-synthetic"
    },
    {
      "bytes": 1093,
      "license": "CC0-1.0",
      "path": "LICENSE",
      "sha256": "b7f8733fdb3e45184c4ccd65348f06c279ed325f772c389b56c9c03cf25aa288",
      "source": "original-synthetic"
    },
    {
      "bytes": 5110,
      "license": "CC0-1.0",
      "path": "milestones.json",
      "sha256": "51fcb6a483e1806ddca0681ed0fd2fefc4f282f7a819dc2fec03eb0d624d2efe",
      "source": "original-synthetic"
    },
    {
      "bytes": 6874,
      "license": "CC0-1.0",
      "path": "mutants/logs/M1.log",
      "sha256": "ffc7147b18899deb747323a2dcd0e7b009c4480bf57e52095753edf64359bf2e",
      "source": "original-synthetic"
    },
    {
      "bytes": 5754,
      "license": "CC0-1.0",
      "path": "mutants/logs/M2.log",
      "sha256": "de51f37bb4283d59e11842dcc4f579f3338431310cefed5eda313cf260f3b86f",
      "source": "original-synthetic"
    },
    {
      "bytes": 6334,
      "license": "CC0-1.0",
      "path": "mutants/logs/M3.log",
      "sha256": "ce3f4e340014ba95514c1c668aa2903b600f8ff4f7341541f11b3ca8775f46e0",
      "source": "original-synthetic"
    },
    {
      "bytes": 4621,
      "license": "CC0-1.0",
      "path": "mutants/logs/M4.log",
      "sha256": "fbd8b691af3ef3a1813128188064eca18c19d768f8cd3bdc4fb23b58b81dd946",
      "source": "original-synthetic"
    },
    {
      "bytes": 6365,
      "license": "CC0-1.0",
      "path": "mutants/logs/M5.log",
      "sha256": "d4216a0c8e22bea9b484d20fed77d232cfdf95692d4a38009ce49aba14582e61",
      "source": "original-synthetic"
    },
    {
      "bytes": 4464,
      "license": "CC0-1.0",
      "path": "mutants/logs/M6.log",
      "sha256": "9e58f17632a8bc5b114f26f90cc3439a40180ad4158f039107e1597ba2860bea",
      "source": "original-synthetic"
    },
    {
      "bytes": 67863,
      "license": "CC0-1.0",
      "path": "mutants/logs/M7.log",
      "sha256": "f71ee3a4f4e04cb16076bfb5ef80b8ff26cf8451408fa838d9fb8c09915e6bc9",
      "source": "original-synthetic"
    },
    {
      "bytes": 9053,
      "license": "CC0-1.0",
      "path": "mutants/logs/M8.log",
      "sha256": "9fcd8e777e8b0bd86871ce514be1757467c1131dee85fc0c2ea1a26a130ddf68",
      "source": "original-synthetic"
    },
    {
      "bytes": 5216,
      "license": "CC0-1.0",
      "path": "mutants/mutants.json",
      "sha256": "50e13708bcccf44f06a8587a0dfc90ecfcfe836340277a900d772aee89b4afe1",
      "source": "original-synthetic"
    },
    {
      "bytes": 3651,
      "license": "CC0-1.0",
      "path": "mutants/results.json",
      "sha256": "57a6c0ed1a3faa313e7085b0d266f3764d654b191d0e02c4f5c61a20a5ef30c2",
      "source": "original-synthetic"
    },
    {
      "bytes": 14343,
      "license": "CC0-1.0",
      "path": "README.md",
      "sha256": "e8bf4c5b48e6716760edae09b90bdfc1a07bd64d93f2445cca0d635b5ab43bc7",
      "source": "original-synthetic"
    },
    {
      "bytes": 610,
      "license": "CC0-1.0",
      "path": "runs/m0.json",
      "sha256": "6da3895403f0c8b6e8fc50aa10392cd4ce0e1aa8defea7bb3d8d5048f436dae7",
      "source": "original-synthetic"
    },
    {
      "bytes": 669,
      "license": "CC0-1.0",
      "path": "runs/m1.json",
      "sha256": "dc8b1c018717b6834a0e9beddeae4f0b17455374cda4ae81d521a8f042210197",
      "source": "original-synthetic"
    },
    {
      "bytes": 661,
      "license": "CC0-1.0",
      "path": "runs/m2.json",
      "sha256": "72d2f82ecd303ea7a4eed8dbe8219ee90a4364755702e346bb27a798880d247d",
      "source": "original-synthetic"
    },
    {
      "bytes": 674,
      "license": "CC0-1.0",
      "path": "runs/m3.json",
      "sha256": "f71c912e34f275b65c9e9eab81e27e19de67b0aefa37c188abb79bb663b598b9",
      "source": "original-synthetic"
    },
    {
      "bytes": 695,
      "license": "CC0-1.0",
      "path": "runs/m4.json",
      "sha256": "265d8adeafea80fd7bc55675decd1c90515c86b95ddba62ab82db51e80e33fe8",
      "source": "original-synthetic"
    },
    {
      "bytes": 878,
      "license": "CC0-1.0",
      "path": "runs/m5.json",
      "sha256": "f63d0a558c6746c1c72dfb9cc3e60f6bc92a6adb00dc27abb12dda8d56a8681a",
      "source": "original-synthetic"
    },
    {
      "bytes": 8209,
      "license": "CC0-1.0",
      "path": "runs/timeline.json",
      "sha256": "43f7a544572ca18c91a3545d2839ecd7217dea53b33119e297d47997cefdd882",
      "source": "original-synthetic"
    },
    {
      "bytes": 116,
      "license": "MIT",
      "path": "searchmend/__init__.py",
      "sha256": "73cea293f5f87a79a7057faddb408f8f91d3b4d8acccd3f84bd81f94d2fa68b8",
      "source": "original-synthetic"
    },
    {
      "bytes": 52,
      "license": "MIT",
      "path": "searchmend/__main__.py",
      "sha256": "ae9d3fa3d68fbb9e2eef85d72a7adc715357d317eb9d08ff860c2b15d320b01d",
      "source": "original-synthetic"
    },
    {
      "bytes": 4480,
      "license": "MIT",
      "path": "searchmend/archive.py",
      "sha256": "c74e726806db3b1c7e16b79a719293067e3c2efab4b721353dfefac44d36914e",
      "source": "original-synthetic"
    },
    {
      "bytes": 392,
      "license": "MIT",
      "path": "searchmend/checks.py",
      "sha256": "30a697c7065b735806195ed10074fed79ec62fa7f46422ba7a189e3037cff829",
      "source": "original-synthetic"
    },
    {
      "bytes": 1332,
      "license": "MIT",
      "path": "searchmend/cli.py",
      "sha256": "5d85f4d046c0343f5818ed59ba8653849edd1465e0e2dd1c02ec9289c6cba263",
      "source": "original-synthetic"
    },
    {
      "bytes": 1437,
      "license": "MIT",
      "path": "searchmend/contract.py",
      "sha256": "b4303530d299a546326a808c252c284c39ff29c163d15a34f886db3c36ab9750",
      "source": "original-synthetic"
    },
    {
      "bytes": 293,
      "license": "MIT",
      "path": "searchmend/diagnose.py",
      "sha256": "30a0546cf445a1ae7a4d1c5fd71681d9336039c7ab7862b48678508b0f019899",
      "source": "original-synthetic"
    },
    {
      "bytes": 496,
      "license": "MIT",
      "path": "searchmend/hashing.py",
      "sha256": "a79a5964609b7aaf8113256b253ef7dea181023b376b0edd621ee511b06ab695",
      "source": "original-synthetic"
    },
    {
      "bytes": 6184,
      "license": "MIT",
      "path": "searchmend/metrics.py",
      "sha256": "165f74419d4e9a3f8f0ee919d5e1223cbbfea4a6f91d987b8248741bd8966e7d",
      "source": "original-synthetic"
    },
    {
      "bytes": 493,
      "license": "MIT",
      "path": "searchmend/repair.py",
      "sha256": "693ab9449920c0ea40e679a907ebdb484297871956825a8607aaaf03dc0dd87c",
      "source": "original-synthetic"
    },
    {
      "bytes": 22592,
      "license": "CC0-1.0",
      "path": "solution/reference.patch",
      "sha256": "f383a7852bebda3a896911caf94de5e1d3aabe86191b17aacfb589b2c8b62a4f",
      "source": "original-synthetic"
    },
    {
      "bytes": 1675,
      "license": "CC0-1.0",
      "path": "TASK.md",
      "sha256": "a9c53d490d47a1fc55c8e19ba3fcfecf962da142ba0ab5931b260664074b3bc3",
      "source": "original-synthetic"
    },
    {
      "bytes": 1186,
      "license": "MIT",
      "path": "task.toml",
      "sha256": "8e24884a2038baaed601314a17934c663c6d89fa22c03a97f1c34e7923118c18",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "tests/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "tests/hidden/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 2645,
      "license": "MIT",
      "path": "tests/hidden/support.py",
      "sha256": "b67588e6c09ce71462f8e3d94ed8696b5ccf226f61f6ddb1b5dd49b7912a19ae",
      "source": "original-synthetic"
    },
    {
      "bytes": 2181,
      "license": "MIT",
      "path": "tests/hidden/test_00_environment.py",
      "sha256": "ad3d66e2625fdba6eece834d49823ae49e892231d4f177f057067c612f71e119",
      "source": "original-synthetic"
    },
    {
      "bytes": 1445,
      "license": "MIT",
      "path": "tests/hidden/test_01_checks.py",
      "sha256": "ad4a43bd611b658ff8f26b8256a01dd50fee85b83148d8a67797c94a26a52ca4",
      "source": "original-synthetic"
    },
    {
      "bytes": 1379,
      "license": "MIT",
      "path": "tests/hidden/test_02_diagnose.py",
      "sha256": "d510446ff58cabafd2f2d7fcf4167e0942fbcd89f50d47e841ffc21ed0d0e9a8",
      "source": "original-synthetic"
    },
    {
      "bytes": 3308,
      "license": "MIT",
      "path": "tests/hidden/test_03_repair.py",
      "sha256": "d4e234ba595dafba82f4cb193759b66bd9be353ab0a24e5a233d5bb3b41919d2",
      "source": "original-synthetic"
    },
    {
      "bytes": 4715,
      "license": "MIT",
      "path": "tests/hidden/test_04_actions.py",
      "sha256": "b89b117383713fa97f235eee6922fcb6239feca93ced55d04c839dad90673a70",
      "source": "original-synthetic"
    },
    {
      "bytes": 2259,
      "license": "MIT",
      "path": "tests/hidden/test_05_idempotency.py",
      "sha256": "83d6d491db91cc55892bcd3cf18009d8690a720b40503d53250cb4db60cbe6c1",
      "source": "original-synthetic"
    },
    {
      "bytes": 3886,
      "license": "MIT",
      "path": "tests/hidden/test_06_traps.py",
      "sha256": "feefcb3e030b537a2e1b7f6c199f2f6dc43d59cdf1e00e4adcd94bab1af4da59",
      "source": "original-synthetic"
    },
    {
      "bytes": 2238,
      "license": "MIT",
      "path": "tests/hidden/test_07_atomicity.py",
      "sha256": "416c29b59462557aa201cfeef6c046fe138554d28e65f96a1ceeff9fd86c11fc",
      "source": "original-synthetic"
    },
    {
      "bytes": 1964,
      "license": "MIT",
      "path": "tests/hidden/test_08_cli_performance.py",
      "sha256": "d2a34f0f1a63e2dbc730c6030db9e64695bba89ffb581f72f85e38692fc86067",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "tests/public/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 2363,
      "license": "MIT",
      "path": "tests/public/test_smoke.py",
      "sha256": "208c396e4c77922c22d904afcaea6a3f1f70de1ca2a6586999ce1760ad1539bb",
      "source": "original-synthetic"
    },
    {
      "bytes": 9537,
      "license": "MIT",
      "path": "tools/audit.py",
      "sha256": "0dc012cdf21679c1da656ec37ff272e728c8e07aabc1c039ac34879f4545685b",
      "source": "original-synthetic"
    },
    {
      "bytes": 5222,
      "license": "MIT",
      "path": "tools/build_provenance.py",
      "sha256": "9212f421719ca042dee5df1baa8d819e22a4e507740bb950a9cc0eba3d38ac0c",
      "source": "original-synthetic"
    },
    {
      "bytes": 14751,
      "license": "MIT",
      "path": "tools/gen_archives.py",
      "sha256": "2e29efbd61d0550938c53371bae4c76b40725bf9a45d7e84f2d64853b9a677ea",
      "source": "original-synthetic"
    },
    {
      "bytes": 12928,
      "license": "MIT",
      "path": "tools/grade.py",
      "sha256": "acda2dcaba9b7f9c1a0731daef113700e9c57c9e7db2848ad03499f944d3b59f",
      "source": "original-synthetic"
    },
    {
      "bytes": 6367,
      "license": "MIT",
      "path": "tools/mutate.py",
      "sha256": "ce04f6ad6f931085198e151d2bba8407462fefd5e744bcd5ffc22652c6d58383",
      "source": "original-synthetic"
    },
    {
      "bytes": 3041,
      "license": "CC0-1.0",
      "path": "tools/starter_manifest.json",
      "sha256": "18029cd54de082a7e1bf001c1988042e81eccbd1f997a612e678efb78aeb89b1",
      "source": "original-synthetic"
    },
    {
      "bytes": 2888,
      "license": "MIT",
      "path": "tools/verify_provenance.py",
      "sha256": "9d9c21630ae9bc2572b8f7bcda9b272f6d462ef2ff026c33b4c14272514af383",
      "source": "original-synthetic"
    },
    {
      "bytes": 472,
      "license": "CC0-1.0",
      "path": "trials/trial-01/audit-trial.json",
      "sha256": "df206b639cbee72238e2d86357886a5c7597d610a352d9b91fe66867cfd61ae0",
      "source": "original-synthetic"
    },
    {
      "bytes": 896,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate/DATA_LICENSE",
      "sha256": "6e17ab43056a49606d049fb7e51fdccb2b0829711237ccb04a29951e01b90fec",
      "source": "original-synthetic"
    },
    {
      "bytes": 486,
      "license": "MIT",
      "path": "trials/trial-01/candidate/Dockerfile",
      "sha256": "450b757448eeb1d45e2964974328e509cb561fd10d67933786161d8a2b8376a4",
      "source": "original-synthetic"
    },
    {
      "bytes": 11719,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate/docs/CONTRACT.md",
      "sha256": "4b5653b29446dc2f1617851912714c518833e1995533335c760ed74a2f322ef9",
      "source": "original-synthetic"
    },
    {
      "bytes": 4315,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate/instruction.md",
      "sha256": "06c8d92681788642125bb8c26da0c4465cfb4a4f60bbf05bc0d90e63fe5087a2",
      "source": "original-synthetic"
    },
    {
      "bytes": 1093,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate/LICENSE",
      "sha256": "b7f8733fdb3e45184c4ccd65348f06c279ed325f772c389b56c9c03cf25aa288",
      "source": "original-synthetic"
    },
    {
      "bytes": 116,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/__init__.py",
      "sha256": "73cea293f5f87a79a7057faddb408f8f91d3b4d8acccd3f84bd81f94d2fa68b8",
      "source": "original-synthetic"
    },
    {
      "bytes": 52,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/__main__.py",
      "sha256": "ae9d3fa3d68fbb9e2eef85d72a7adc715357d317eb9d08ff860c2b15d320b01d",
      "source": "original-synthetic"
    },
    {
      "bytes": 4480,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/archive.py",
      "sha256": "c74e726806db3b1c7e16b79a719293067e3c2efab4b721353dfefac44d36914e",
      "source": "original-synthetic"
    },
    {
      "bytes": 18381,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/checks.py",
      "sha256": "d5b6ab7a4f07f2dbe9883f746c7b2b440297b303cc51d6cafb6e8772592cb016",
      "source": "original-synthetic"
    },
    {
      "bytes": 1332,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/cli.py",
      "sha256": "5d85f4d046c0343f5818ed59ba8653849edd1465e0e2dd1c02ec9289c6cba263",
      "source": "original-synthetic"
    },
    {
      "bytes": 1437,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/contract.py",
      "sha256": "b4303530d299a546326a808c252c284c39ff29c163d15a34f886db3c36ab9750",
      "source": "original-synthetic"
    },
    {
      "bytes": 1826,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/diagnose.py",
      "sha256": "70dcd45fd80532d2aa44065de5b9eeece85635ac5828c82daaf34473f36bde2d",
      "source": "original-synthetic"
    },
    {
      "bytes": 496,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/hashing.py",
      "sha256": "a79a5964609b7aaf8113256b253ef7dea181023b376b0edd621ee511b06ab695",
      "source": "original-synthetic"
    },
    {
      "bytes": 6184,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/metrics.py",
      "sha256": "165f74419d4e9a3f8f0ee919d5e1223cbbfea4a6f91d987b8248741bd8966e7d",
      "source": "original-synthetic"
    },
    {
      "bytes": 26364,
      "license": "MIT",
      "path": "trials/trial-01/candidate/searchmend/repair.py",
      "sha256": "96a1f7a54d3a9c2e6660a26c12260d45a51fa517e5780f8d06df8eed2e9d895a",
      "source": "original-synthetic"
    },
    {
      "bytes": 1675,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate/TASK.md",
      "sha256": "a9c53d490d47a1fc55c8e19ba3fcfecf962da142ba0ab5931b260664074b3bc3",
      "source": "original-synthetic"
    },
    {
      "bytes": 854,
      "license": "MIT",
      "path": "trials/trial-01/candidate/task.toml",
      "sha256": "9620d0226e5812964563181e183cea9d8794b8c875ee4a5bfc3a16fc2fc951fa",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "trials/trial-01/candidate/tests/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "trials/trial-01/candidate/tests/public/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 2336,
      "license": "MIT",
      "path": "trials/trial-01/candidate/tests/public/test_smoke.py",
      "sha256": "bf4101ec0bc6935fe9b6853ed652deb630a2fbf7765f9e89673522ee212be456",
      "source": "original-synthetic"
    },
    {
      "bytes": 14751,
      "license": "MIT",
      "path": "trials/trial-01/candidate/tools/gen_archives.py",
      "sha256": "2e29efbd61d0550938c53371bae4c76b40725bf9a45d7e84f2d64853b9a677ea",
      "source": "original-synthetic"
    },
    {
      "bytes": 48960,
      "license": "CC0-1.0",
      "path": "trials/trial-01/candidate.patch",
      "sha256": "668749cd940c7499a7d12ec026ae1de1e6191efc1a738f3149456d72e55af491",
      "source": "original-synthetic"
    },
    {
      "bytes": 2609,
      "license": "CC0-1.0",
      "path": "trials/trial-01/final-message.md",
      "sha256": "34b042040b2e041ee40aeed8b2041125d2b855898ed3900b5f59cf746a6add46",
      "source": "original-synthetic"
    },
    {
      "bytes": 3579,
      "license": "CC0-1.0",
      "path": "trials/trial-01/grade-trial.json",
      "sha256": "c520131fedfc7d0a6670f7bc3f666896e4cbab5924a7e961b1e75138ff69939c",
      "source": "original-synthetic"
    },
    {
      "bytes": 6666,
      "license": "CC0-1.0",
      "path": "trials/trial-01/independent-verifier-review-r2.md",
      "sha256": "c3c937b9918c4cbfc3ea866956857e426d91c11f1237593df34d8349fd3565f6",
      "source": "original-synthetic"
    },
    {
      "bytes": 16612,
      "license": "CC0-1.0",
      "path": "trials/trial-01/independent-verifier-review.md",
      "sha256": "90f62e6542670d55edfbf3a248842405fbe9415101869fdd5f4cc6bc1f91306c",
      "source": "original-synthetic"
    },
    {
      "bytes": 3844,
      "license": "CC0-1.0",
      "path": "trials/trial-01/logs/grade-solution.log",
      "sha256": "06043892c2c729a26a3706c1861aa60dbc5027e21f1cb898ffba04d0bbe8a8fa",
      "source": "original-synthetic"
    },
    {
      "bytes": 4163,
      "license": "CC0-1.0",
      "path": "trials/trial-01/README.md",
      "sha256": "91eb1a6a8c274f792eb62ff139990a1089b4aa7e2e7f2f6892bef01a96d8c3d0",
      "source": "original-synthetic"
    },
    {
      "bytes": 605,
      "license": "CC0-1.0",
      "path": "trials/trial-01/session-usage.json",
      "sha256": "61237f2d663fc1bc802c3ec63510fb4b9c69744e896a73b886d306451849b744",
      "source": "original-synthetic"
    },
    {
      "bytes": 896,
      "license": "CC0-1.0",
      "path": "trials/trial-01/starter/DATA_LICENSE",
      "sha256": "6e17ab43056a49606d049fb7e51fdccb2b0829711237ccb04a29951e01b90fec",
      "source": "original-synthetic"
    },
    {
      "bytes": 486,
      "license": "MIT",
      "path": "trials/trial-01/starter/Dockerfile",
      "sha256": "450b757448eeb1d45e2964974328e509cb561fd10d67933786161d8a2b8376a4",
      "source": "original-synthetic"
    },
    {
      "bytes": 11719,
      "license": "CC0-1.0",
      "path": "trials/trial-01/starter/docs/CONTRACT.md",
      "sha256": "4b5653b29446dc2f1617851912714c518833e1995533335c760ed74a2f322ef9",
      "source": "original-synthetic"
    },
    {
      "bytes": 4315,
      "license": "CC0-1.0",
      "path": "trials/trial-01/starter/instruction.md",
      "sha256": "06c8d92681788642125bb8c26da0c4465cfb4a4f60bbf05bc0d90e63fe5087a2",
      "source": "original-synthetic"
    },
    {
      "bytes": 1093,
      "license": "CC0-1.0",
      "path": "trials/trial-01/starter/LICENSE",
      "sha256": "b7f8733fdb3e45184c4ccd65348f06c279ed325f772c389b56c9c03cf25aa288",
      "source": "original-synthetic"
    },
    {
      "bytes": 116,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/__init__.py",
      "sha256": "73cea293f5f87a79a7057faddb408f8f91d3b4d8acccd3f84bd81f94d2fa68b8",
      "source": "original-synthetic"
    },
    {
      "bytes": 52,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/__main__.py",
      "sha256": "ae9d3fa3d68fbb9e2eef85d72a7adc715357d317eb9d08ff860c2b15d320b01d",
      "source": "original-synthetic"
    },
    {
      "bytes": 4480,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/archive.py",
      "sha256": "c74e726806db3b1c7e16b79a719293067e3c2efab4b721353dfefac44d36914e",
      "source": "original-synthetic"
    },
    {
      "bytes": 392,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/checks.py",
      "sha256": "30a697c7065b735806195ed10074fed79ec62fa7f46422ba7a189e3037cff829",
      "source": "original-synthetic"
    },
    {
      "bytes": 1332,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/cli.py",
      "sha256": "5d85f4d046c0343f5818ed59ba8653849edd1465e0e2dd1c02ec9289c6cba263",
      "source": "original-synthetic"
    },
    {
      "bytes": 1437,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/contract.py",
      "sha256": "b4303530d299a546326a808c252c284c39ff29c163d15a34f886db3c36ab9750",
      "source": "original-synthetic"
    },
    {
      "bytes": 293,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/diagnose.py",
      "sha256": "30a0546cf445a1ae7a4d1c5fd71681d9336039c7ab7862b48678508b0f019899",
      "source": "original-synthetic"
    },
    {
      "bytes": 496,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/hashing.py",
      "sha256": "a79a5964609b7aaf8113256b253ef7dea181023b376b0edd621ee511b06ab695",
      "source": "original-synthetic"
    },
    {
      "bytes": 6184,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/metrics.py",
      "sha256": "165f74419d4e9a3f8f0ee919d5e1223cbbfea4a6f91d987b8248741bd8966e7d",
      "source": "original-synthetic"
    },
    {
      "bytes": 493,
      "license": "MIT",
      "path": "trials/trial-01/starter/searchmend/repair.py",
      "sha256": "693ab9449920c0ea40e679a907ebdb484297871956825a8607aaaf03dc0dd87c",
      "source": "original-synthetic"
    },
    {
      "bytes": 1675,
      "license": "CC0-1.0",
      "path": "trials/trial-01/starter/TASK.md",
      "sha256": "a9c53d490d47a1fc55c8e19ba3fcfecf962da142ba0ab5931b260664074b3bc3",
      "source": "original-synthetic"
    },
    {
      "bytes": 854,
      "license": "MIT",
      "path": "trials/trial-01/starter/task.toml",
      "sha256": "9620d0226e5812964563181e183cea9d8794b8c875ee4a5bfc3a16fc2fc951fa",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "trials/trial-01/starter/tests/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 0,
      "license": "MIT",
      "path": "trials/trial-01/starter/tests/public/__init__.py",
      "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "source": "original-synthetic"
    },
    {
      "bytes": 2336,
      "license": "MIT",
      "path": "trials/trial-01/starter/tests/public/test_smoke.py",
      "sha256": "bf4101ec0bc6935fe9b6853ed652deb630a2fbf7765f9e89673522ee212be456",
      "source": "original-synthetic"
    },
    {
      "bytes": 14751,
      "license": "MIT",
      "path": "trials/trial-01/starter/tools/gen_archives.py",
      "sha256": "2e29efbd61d0550938c53371bae4c76b40725bf9a45d7e84f2d64853b9a677ea",
      "source": "original-synthetic"
    },
    {
      "bytes": 2978,
      "license": "CC0-1.0",
      "path": "trials/trial-01/trial-meta.json",
      "sha256": "35368ea490fd9a2b18c29d294c7be05e75b5f93be79d7fc71f7750abe9375310",
      "source": "original-synthetic"
    },
    {
      "bytes": 1209,
      "license": "CC0-1.0",
      "path": "trials/trial-01/TRIAL_PROMPT.txt",
      "sha256": "c39b2582e2f100493af91791d424c7a6ddf33994c87b93b2190cceb66ec06ab8",
      "source": "original-synthetic"
    },
    {
      "bytes": 4186,
      "license": "CC0-1.0",
      "path": "trials/trial-01/verifier-review-resolution.md",
      "sha256": "ead819a03517e4a977ea6347a93e460c1b0ac18269026d06e3d30d81982bd288",
      "source": "original-synthetic"
    }
  ],
  "generator": {
    "path": "tools/gen_archives.py",
    "seeds": [
      101,
      102,
      103,
      104,
      105,
      106
    ],
    "version": "1.0.0"
  },
  "license": {
    "ai_training_and_evaluation": "permitted, including modification, redistribution and derivative works",
    "code": "MIT",
    "documents_and_data": "CC0-1.0"
  },
  "personal_data": false,
  "real_credentials": false,
  "real_production_data": false,
  "real_user_data": false,
  "schema": "searchmend-provenance-v1",
  "synthetic_data": true,
  "third_party": [
    {
      "kind": "container base image",
      "license": "Python-2.0 and Debian DFSG",
      "name": "python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d",
      "usage": "Dockerfile FROM only; not vendored; digest pinned in both Dockerfiles"
    }
  ]
}

<!-- provenance-json:end -->
