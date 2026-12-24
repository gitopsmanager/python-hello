# python-hello

A small web app, and the one workflow that builds its image and deploys it to
a Kubernetes cluster through Argo CD. It is the example app of the
[GitOps Manager](https://gitopsmanager.io) reference stack: the last step
after cluster, then core stack, so you can see a build and a deployment work
end to end and copy the pattern for your own apps.

The app is one page and one picture, served by Python's standard library on
port 8000. Nothing to learn there; the workflow is the point.

## What is here

| Path | What it is |
|---|---|
| `server.py`, `bg.jpg` | The app. `GET /healthz` answers `ok` for the probes. |
| `Dockerfile` | Ubuntu 26.04 LTS and its own `python3`; runs as a non-root user. |
| `deploy/base` | Deployment, Service, Ingress and Traefik IngressRoute. |
| `deploy/overlays/default` | The overlay that is deployed. |
| `.github/workflows/build-and-deploy.yml` | Build, then deploy. |

## How the workflow runs

1. **build**, on a GitHub-hosted runner, with
   [multicloud-build-action](https://github.com/gitopsmanager/multicloud-build-action).
   The image is tagged with the workflow run's ID.
2. **load**, only when `push` is `file`: a runner that can reach the cluster's
   own registry takes the image file and pushes it there.
3. **deploy**, with [k8s-deploy](https://github.com/gitopsmanager/k8s-deploy),
   on a runner that can reach Argo CD: the manifests are filled in for the
   cluster, written to your continuous-deployment repo, and Argo CD syncs them.

The app then answers at
`https://<cluster>-<namespace>-python-hello.<the cluster's DNS zone>`.

### Where the image goes (`push`)

| `push` | The image goes to | Sign-in |
|---|---|---|
| `file` | A file, kept as a workflow artifact for a day, then loaded into the registry `LOAD_REGISTRY` names by the deploy runner. For a local k3s cluster, and for a cloud cluster whose runner is in that cloud. | None from GitHub. For Google Artifact Registry, Amazon ECR or Azure Container Registry the deploy runner signs in as its own identity in that cloud, which needs the right to push |
| `aws` | Amazon ECR | GitHub OIDC, a role |
| `azure` | Azure Container Registry | GitHub OIDC, an app registration or managed identity |
| `gcp` | Google Artifact Registry | GitHub OIDC, Workload Identity Federation |
| `all` | Every registry you have set a variable for | As above |
| `none` | Nowhere: build only, no deployment | None |

No stored cloud keys are used. The cluster pulls from the
`container_registry` its entry in the environment map names, so that is the
one registry that has to receive the image.

## Settings

The workflow reads repository variables and secrets (Settings, Secrets and
variables, Actions). Called from another repo, it reads that repo's.

### Variables

| Variable | Needed for | Example |
|---|---|---|
| `CD_REPO` | deploy | `continuous-deployment` |
| `CD_REPO_ORG` | deploy, when it is not this repo's owner | `my-org` |
| `ENV_MAP` | deploy, unless the runner has its own `ENV_MAP` | see below |
| `DEPLOY_RUNNER` | load and deploy; default `gom-local` | `gom-local` |
| `LOAD_REGISTRY` | `file`; default `gom-registry:5000` | `gom-registry:5000`, or a cloud registry such as `<location>-docker.pkg.dev/<project>/<repository>` |
| `LOAD_REGISTRY_PLAIN_HTTP` | `file`; default `true` | `false` for a registry with a trusted certificate. Ignored for a cloud registry, which is always HTTPS |
| `AWS_REGISTRY` | `aws` | `<account>.dkr.ecr.<region>.amazonaws.com` |
| `AWS_ECR_OIDC_ROLE_ARN` | `aws` | `arn:aws:iam::<account>:role/<role>` |
| `AZURE_REGISTRY` | `azure` | `<name>.azurecr.io` |
| `AZURE_ACR_OIDC_CLIENT_ID`, `AZURE_ACR_OIDC_TENANT_ID` | `azure` | |
| `GCP_REGISTRY` | `gcp` | `<location>-docker.pkg.dev/<project>/<repository>` |
| `GCP_AR_OIDC_WORKLOAD_IDENTITY_PROVIDER` | `gcp` | `projects/<number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>` |
| `GCP_AR_OIDC_SERVICE_ACCOUNT` | `gcp`, when the pool signs in as a service account | `<name>@<project>.iam.gserviceaccount.com` |

`ENV_MAP` is the JSON k8s-deploy reads; its README has the full form. One
local cluster:

```json
{
  "dev": {
    "cluster_count": 1,
    "clusters": [
      {
        "cluster": "k3s-local",
        "cloud": "",
        "dns_zone": "k3s.localhost",
        "container_registry": "gom-registry:5000",
        "uami_map": []
      }
    ]
  }
}
```

### Secrets

| Secret | What it is |
|---|---|
| `CONTINUOUS_DEPLOYMENT_GH_APP_ID`, `CONTINUOUS_DEPLOYMENT_GH_APP_PRIVATE_KEY` | The GitHub App that may write to the continuous-deployment repo. |
| `ARGOCD_USERNAME`, `ARGOCD_PASSWORD` | An Argo CD account that may create and sync applications. Leave them out when the deploy runner can read the cluster's admin password from where its create stored it: k8s-deploy looks it up (its README, "Secrets"). The same goes for the two secrets above on a cloud runner that can read the App from its cloud's secret store. |
| `ARGOCD_CA_CERT` | Only when Argo CD's certificate is from your own authority (mkcert on a local cluster): that authority's public certificate, as PEM. |

## Running it

**By hand:** Actions, *build and deploy*, *Run workflow*. Choose where the
image goes, the environment, and the namespace.

**From another workflow**, such as the last step of a core stack install. The
jobs then run as that repo, on its runners, with its variables and secrets:

```yaml
jobs:
  example-app:
    permissions:
      contents: read
      id-token: write
      actions: read
    uses: gitopsmanager/python-hello/.github/workflows/build-and-deploy.yml@main
    with:
      push: file
      target_environment: dev
      deploy_runner: gom-local
    secrets: inherit
```

**For your own app:** fork or copy this repo, change `IMAGE_NAME`, the
manifests and the Dockerfile, and pass your repo as `source_repository` when
you call the workflow from elsewhere.

## The manifests

Files under `deploy/` are templates. k8s-deploy fills in these values before
it writes them to the continuous-deployment repo:

| Value | Filled with |
|---|---|
| `{{ cluster_name }}` | The cluster being deployed to |
| `{{ namespace }}` | The `namespace` input |
| `{{ dns_zone }}` | That cluster's DNS zone |

The Deployment's image is the bare name `python-hello`. k8s-deploy sets the
registry and the tag in the overlay, so no manifest here names a registry.

## Running the app on its own

```bash
python3 server.py            # http://localhost:8000
docker build -t python-hello . && docker run --rm -p 8000:8000 python-hello
```

## Contributing

Pull requests are welcome. Everyone whose commits are in one signs the
[Contributor License Agreement](https://github.com/gitopsmanager/cla/blob/main/CLA.md)
once, by a comment on the pull request; a bot asks for it.

## Credits

`bg.jpg` is the photo
["White Smoke of a Space Craft"](https://www.pexels.com/photo/white-smoke-of-a-space-craft-73872/)
from Pexels, free to use under the
[Pexels License](https://www.pexels.com/license/). It is not covered by this
repo's Apache licence.

## Licence

[Apache License 2.0](LICENSE). Copyright (c) 2026 GitOps Manager, S.L. The
photo is excepted; see Credits.
