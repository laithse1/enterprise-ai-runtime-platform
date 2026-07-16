# Kubernetes Local Demo

These manifests run the AI Gateway plus local demo Redis and PostgreSQL in a namespace called `ai-platform`.

## kind

```powershell
kind create cluster --name ai-platform
docker build -t ai-gateway:local apps/ai-gateway
kind load docker-image ai-gateway:local --name ai-platform
kubectl apply -k infra/kubernetes
kubectl -n ai-platform wait --for=condition=complete job/ai-gateway-migrations --timeout=120s
kubectl -n ai-platform port-forward service/ai-gateway 8000:80
```

## minikube

```powershell
minikube start
minikube image build -t ai-gateway:local apps/ai-gateway
kubectl apply -k infra/kubernetes
kubectl -n ai-platform wait --for=condition=complete job/ai-gateway-migrations --timeout=120s
kubectl -n ai-platform port-forward service/ai-gateway 8000:80
```

No real secrets are included. Replace values in `secret.yaml` or use an external secret manager before deploying anywhere beyond a local demo.
