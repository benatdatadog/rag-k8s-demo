# RAG K8s Demo - Detailed Setup Guide

This guide provides comprehensive instructions for deploying the RAG system in Kubernetes with Datadog LLM observability.

## Prerequisites

### Required Software
- **Docker Desktop** with Kubernetes enabled (for local development)
- **kubectl** configured to access your cluster
- **Git** for version control
- **Python 3.11+** (for local development)

### Required Accounts & Keys
- **OpenAI API Key**: Get from [OpenAI Platform](https://platform.openai.com/api-keys)
- **Datadog Account**: Sign up at [Datadog](https://www.datadoghq.com/)
- **Datadog API Key**: Generate from Datadog → Organization Settings → API Keys

### Kubernetes Cluster Requirements
- **Datadog Agent** deployed in cluster (typically in `otel-demo` namespace)
- **Minimum Resources**: 2 CPU cores, 4GB RAM available
- **Storage**: 5GB for container images and logs

## Quick Setup (5 minutes)

### 1. Clone and Configure

```bash
# Clone the repository
git clone <your-repo-url>
cd rag-k8s-demo

# Create secrets (replace with your actual keys)
kubectl create namespace rag-system
kubectl create secret generic rag-secrets \
  --namespace=rag-system \
  --from-literal=OPENAI_API_KEY="sk-your-openai-key" \
  --from-literal=DD_API_KEY="your-datadog-key"
```

### 2. Deploy to Kubernetes

```bash
# Apply all manifests
kubectl apply -f k8s/

# Wait for deployment
kubectl wait --for=condition=available --timeout=300s deployment/rag-app -n rag-system
```

### 3. Access the Application

```bash
# Option 1: Port forward (recommended for local development)
kubectl port-forward svc/rag-service 8080:80 -n rag-system

# Option 2: NodePort (if configured)
# Access via http://localhost:30080

# Test the health endpoint
curl http://localhost:8080/health
```

## Detailed Setup

### Step 1: Environment Preparation

#### Enable Kubernetes in Docker Desktop
1. Open Docker Desktop
2. Go to Settings → Kubernetes
3. Check "Enable Kubernetes"
4. Click "Apply & restart"

#### Verify kubectl Access
```bash
kubectl cluster-info
kubectl get nodes
```

### Step 2: Datadog Agent Setup

If you don't have the Datadog Agent deployed:

```bash
# Add Datadog Helm repository
helm repo add datadog https://helm.datadoghq.com
helm repo update

# Create namespace
kubectl create namespace otel-demo

# Install Datadog Agent (replace YOUR_API_KEY)
helm install datadog-agent datadog/datadog \
  --namespace otel-demo \
  --set datadog.apiKey=YOUR_API_KEY \
  --set datadog.site=datadoghq.com \
  --set datadog.logs.enabled=true \
  --set datadog.apm.enabled=true \
  --set datadog.processAgent.enabled=true
```

Verify the agent is running:
```bash
kubectl get pods -n otel-demo -l app.kubernetes.io/name=datadog-agent
```

### Step 3: Build Container Image

#### Local Build
```bash
# Build the image
docker build -t rag-k8s-demo:latest .

# Test locally (optional)
docker run -p 8080:8000 \
  -e OPENAI_API_KEY="your-key" \
  -e DD_API_KEY="your-dd-key" \
  rag-k8s-demo:latest
```

#### Push to Registry (for production)
```bash
# Tag for your registry
docker tag rag-k8s-demo:latest your-registry.com/rag-k8s-demo:latest

# Push to registry
docker push your-registry.com/rag-k8s-demo:latest

# Update deployment.yaml with your image URL
```

### Step 4: Configure Secrets

#### Create Secret Manually
```bash
# Create the namespace
kubectl create namespace rag-system

# Create secrets
kubectl create secret generic rag-secrets \
  --namespace=rag-system \
  --from-literal=OPENAI_API_KEY="sk-your-actual-openai-key-here" \
  --from-literal=DD_API_KEY="your-actual-datadog-key-here"
```

#### Verify Secret Creation
```bash
kubectl get secrets -n rag-system
kubectl describe secret rag-secrets -n rag-system
```

### Step 5: Deploy Application

#### Apply Manifests
```bash
# Apply all configurations
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

#### Monitor Deployment
```bash
# Watch deployment progress
kubectl get pods -n rag-system -w

# Check deployment status
kubectl rollout status deployment/rag-app -n rag-system

# View logs
kubectl logs -f deployment/rag-app -n rag-system
```

### Step 6: Verify Installation

#### Health Checks
```bash
# Port forward
kubectl port-forward svc/rag-service 8080:80 -n rag-system

# Test health endpoint
curl http://localhost:8080/health

# Test RAG functionality
curl -X POST http://localhost:8080/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I reset my password?", "top_k": 4}'
```

#### Web Interface
Open your browser to http://localhost:8080 to access the web UI.

## Configuration Options

### Environment Variables (ConfigMap)

| Variable | Purpose | Default |
|----------|---------|---------|
| `FAQ_DIR` | Directory containing FAQ documents | `faqs` |
| `LLM_MODEL` | OpenAI model for completions | `gpt-3.5-turbo` |
| `EMBED_MODEL` | OpenAI model for embeddings | `text-embedding-ada-002` |
| `CHUNK_SIZE` | Text chunk size for embeddings | `200` |
| `TOP_K_DEFAULT` | Default number of results | `4` |
| `DD_AGENT_HOST` | Datadog agent hostname | `datadog-agent.otel-demo.svc.cluster.local` |

### Resource Limits

The deployment includes sensible defaults:
- **CPU**: 500m request, 1000m limit
- **Memory**: 512Mi request, 1Gi limit
- **Replicas**: 2 (for high availability)

### Security Settings

- Runs as non-root user (UID 1001)
- Read-only root filesystem where possible
- Network policies can be added for additional isolation
- Secrets are mounted as environment variables

## Troubleshooting

### Common Issues

#### 1. Pod CrashLoopBackOff
```bash
# Check pod logs
kubectl logs -f deployment/rag-app -n rag-system

# Check pod events
kubectl describe pod -n rag-system -l app.kubernetes.io/name=rag-k8s-demo
```

**Common causes:**
- Missing or invalid API keys
- Datadog agent not accessible
- Insufficient resources

#### 2. Service Not Accessible
```bash
# Check service status
kubectl get svc -n rag-system

# Check endpoints
kubectl get endpoints -n rag-system

# Test service internally
kubectl run debug --image=curlimages/curl --rm -i --restart=Never -- \
  curl -v http://rag-service.rag-system.svc.cluster.local/health
```

#### 3. Datadog Traces Not Appearing
```bash
# Check agent connectivity
kubectl exec -it deployment/rag-app -n rag-system -- \
  curl -v http://datadog-agent.otel-demo.svc.cluster.local:8126/info

# Check agent logs
kubectl logs -f -n otel-demo -l app.kubernetes.io/name=datadog-agent
```

#### 4. OpenAI API Errors
```bash
# Verify API key is set
kubectl get secret rag-secrets -n rag-system -o jsonpath='{.data.OPENAI_API_KEY}' | base64 -d

# Test API key manually
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"
```

### Performance Tuning

#### Scale Replicas
```bash
# Scale up for more capacity
kubectl scale deployment/rag-app --replicas=4 -n rag-system

# Scale down to save resources
kubectl scale deployment/rag-app --replicas=1 -n rag-system
```

#### Adjust Resources
Edit `k8s/deployment.yaml` and modify the resources section:
```yaml
resources:
  requests:
    memory: "1Gi"     # Increase for better performance
    cpu: "1000m"
  limits:
    memory: "2Gi"     # Increase for large documents
    cpu: "2000m"
```

## Monitoring and Observability

### Datadog Dashboard

Key metrics to monitor:
- **Response Time**: API latency percentiles
- **Token Usage**: OpenAI API consumption and costs
- **Error Rates**: Failed requests and causes
- **Resource Utilization**: CPU, memory, and network

### Kubernetes Monitoring
```bash
# Resource usage
kubectl top pods -n rag-system

# Events
kubectl get events -n rag-system --sort-by='.lastTimestamp'

# Pod status
kubectl get pods -n rag-system -o wide
```

### Application Logs
```bash
# Follow all application logs
kubectl logs -f deployment/rag-app -n rag-system

# Filter for errors
kubectl logs deployment/rag-app -n rag-system | grep -i error

# Export logs for analysis
kubectl logs deployment/rag-app -n rag-system > rag-app.log
```

## Production Considerations

### Security Hardening
- Use network policies to restrict pod communication
- Implement pod security policies/standards
- Regular security scanning with tools like Trivy
- Rotate secrets regularly

### High Availability
- Deploy across multiple nodes using anti-affinity rules
- Use persistent storage for any stateful components
- Implement proper backup and disaster recovery

### Cost Optimization
- Monitor OpenAI API usage and implement rate limiting
- Use horizontal pod autoscaling based on CPU/memory
- Consider using cheaper embedding models for non-critical workloads

### Maintenance
- Regular updates of base images and dependencies
- Automated vulnerability scanning
- Performance testing under load
- Capacity planning based on usage patterns

## Support

For issues or questions:
1. Check this documentation and troubleshooting section
2. Review application logs and Kubernetes events
3. Consult the Datadog documentation for observability issues
4. Create an issue in the project repository
