# SwiftDeploy – HNG DevOps Stage 4A

SwiftDeploy is a small deployment tool that uses a single `manifest.yaml` as the source of truth to:

- generate `nginx.conf` and `docker-compose.yml`
- run a Python HTTP service in `stable` or `canary` mode
- manage lifecycle via `init`, `validate`, `deploy`, `promote`, and `teardown`

## Project structure

```text
.
├── manifest.yaml
├── swiftdeploy
├── nginx.conf              # generated
├── docker-compose.yml      # generated
├── app/
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
└── templates/
    ├── nginx.conf.j2
    └── docker-compose.yml.j2
