# Reproduction environments

## Numerical replay

Use CPython 3.11.9 and NumPy 2.4.6 for the configuration that produced the archived CSVs. The main verification script never installs packages, calls an external model or accesses the network. Use the `-B` option. Assertions are part of the verifier. Running under `-O` would remove them. `choose.py`, `walkthrough.py`, `exact.py`, `robust.py`, `robust_check.py`, `theory.py`, `application.py`, `future.py` and `verify.py --hashes` use the Python standard library alone. The exact search may be expensive for a new problem with many different environments.

## Optional original-input reconstruction

First read [SOURCES.md](SOURCES.md). These commands need previously installed, lawfully available software, access to the pinned public inputs and an isolated research workspace. The current Python driver alone retrieves inputs. Older workers operate over local pipes. Use an isolated disposable environment for unsupported software and restrict worker access appropriately. The code does not provide an operating-system sandbox.

Every path in [config.example.json](data/config.example.json) is illustrative. Make a separate local configuration with absolute, resolved paths. Set the working directory, output, temporary, model and cache variables to workspace-specific locations before starting. On the original host all task writes were directed to a dedicated E-drive project. Preserve `-I -B -X utf8` on the driver. Do not change the example or any other distributed file in place.

| Code | ERRANT | spaCy | English model | Interpreter on the audit host |
|---|---|---|---|---|
| 200 | 2.0.0 | 1.9.0 | en_core_web_sm 1.2.0 | CPython 3.6.8 |
| 223, 230, 231, 232, 233 | 2.2.3, 2.3.0 through 2.3.3 | 2.3.9 | en_core_web_sm 2.3.1 | CPython 3.11.9 |
| 300 | 3.0.0 | 3.7.4 | en_core_web_sm 3.7.1 | CPython 3.11.9 |
| m2 | NUS M² 3.2 | — | — | CPython 2.7.18 |

[software.json](data/software.json) records 31 legacy sources, 43 dependencies of the newer workers, six supplemental distributions, the scorer revision and the historical Python 2 distribution. Only manifests are bundled. The inventory files identify the exact local projection of the software. They specify every path and digest required for the matching Windows x64 installation. A different installation must be validated independently. Reproducing a historical environment is optional for the numerical audit.

* The 3.6.8 runtime uses the embedded Python distribution. Its `python36._pth` contains three CRLF-terminated lines with `python36.zip`, `.` and `packages`. Project the runtime files listed in [runtime.sha256](data/runtime.sha256). For conda archives remove the prefix `Lib/site-packages/`. Ordinary wheel contents go under `packages`. For other packages, remove the distribution root before locating the package directory. Tests, unused modules and installers that do not appear in the inventory were excluded.
* The other ERRANT workers read isolated Python 3.11 package directories. Package records specify the destination folder and the hash of their members. Wheel paths are relative to that folder. For the 2.3.1 model archive keep the `en_core_web_sm` subtree below the distribution root. Exclude bytecode and path files. The checked import order is the one in the example. In particular, NumPy 1.26.4 is the worker dependency for these versions. The driver uses NumPy 2.4.6 separately. The entry with code 200 uses an already isolated interpreter. The optional `imports` list for later releases precedes the standard library and removes ordinary site-packages on these workers. Use only trusted installations.
* The M² diagnostic uses the three scorer modules named in `m2_worker.py`. The worker verifies their hashes and the interpreter version. The runtime projection uses the files under `tools/` of the historical Python distribution with that prefix removed. The combined test reference is the unaugmented `official-2014.combined.m2` file. The worker passes the inputs in memory and verifies the reference results for IITB and UFC. It sends no data to an evaluation service.

To check a matching installation using only local reads, run the following from the unpacked numerical directory. Substitute the actual absolute paths. Each of the three flags can be used separately. [environment.sha256](data/environment.sha256) covers only the dependency directories used here, including the isolated M² installation. [patch.sha256](data/patch.sha256) covers the extra wheel projection.

```text
python -I -B -X utf8 check_software.py --legacy36 ABSOLUTE_LEGACY_ROOT --deps ABSOLUTE_DEPENDENCIES --patch ABSOLUTE_EXTRA
```

The optional commands below make fresh public GET requests. They are unnecessary for verifying the numerical algorithms. They compare in memory with the archived numerical files. Use the research flag only after checking access conditions. Never pass a configuration file supplied by an untrusted third party. Run archives sequentially. Some historical sites can change or restrict access. An unavailable input leaves that part unverified.

```text
python -I -B -X utf8 collect.py --config LOCAL_CONFIG --noncommercial-research --jobs 2 BEA
python -I -B -X utf8 blind_source.py --config LOCAL_CONFIG --noncommercial-research
python -I -B -X utf8 focal_source.py --config LOCAL_CONFIG --noncommercial-research CoNLL
python -I -B -X utf8 keys_source.py --config LOCAL_CONFIG --noncommercial-research
python -I -B -X utf8 application_source.py --config LOCAL_CONFIG --noncommercial-research Wiki-test
python -I -B -X utf8 rendered.py --config LOCAL_CONFIG --noncommercial-research
```

For `collect.py` repeat for `CoNLL`, `FCE-dev`, `Wiki-dev`, `FCE-test` and `Wiki-test`. For `focal_source.py` and `application_source.py` run each of `BEA`, `CoNLL` and `Wiki-test`. Only `rendered.py` needs the `m2` entry. The blind check reclassifies the archived edit coordinates. The application check rebuilds compressed equality classes. `keys_source.py` checks inconsistent labels on shared keys in the selected CoNLL examples. No code from a data repository is fetched and executed by these scripts.
