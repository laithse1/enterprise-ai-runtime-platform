# Deployment

## Local Docker

```powershell
docker compose up --build
```

This starts the gateway, PostgreSQL, Redis, Prometheus, Grafana, and an OpenTelemetry Collector.

## Kubernetes

The Kubernetes demo manifests are in `infra/kubernetes`.

```powershell
docker build -t ai-gateway:local apps/ai-gateway
kubectl apply -k infra/kubernetes
kubectl -n ai-platform wait --for=condition=complete job/ai-gateway-migrations --timeout=120s
kubectl -n ai-platform port-forward service/ai-gateway 8000:80
```

Production changes before real deployment:

- use managed PostgreSQL and Redis
- use an external secret manager
- publish a versioned container image
- run migrations in CI/CD or with the included Kubernetes migration Job
- configure OTLP export to the organization tracing backend
- add ingress, TLS, network policies, and pod disruption budgets

The local Kubernetes manifests already include a migration Job, a PodDisruptionBudget, and basic ingress NetworkPolicies. For a real cluster, pair these with a CNI that enforces NetworkPolicy, managed secrets, and a TLS-enabled ingress controller.
