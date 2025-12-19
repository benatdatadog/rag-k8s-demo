# RAG Kubernetes Demo

A production-ready Retrieval-Augmented Generation (RAG) system deployed on Kubernetes with comprehensive Datadog LLM observability.

## 🎯 Overview

This project demonstrates enterprise-grade RAG deployment in Kubernetes, featuring:

- **Intelligent FAQ System**: Semantic search through company documents with AI-generated responses
- **Kubernetes Native**: Deployed in isolated namespace with proper resource management
- **Datadog LLM Observability**: Complete trace capture, token usage tracking, and performance monitoring
- **Production Ready**: Health checks, graceful shutdown, and CI/CD pipeline

## 🏗️ Architecture

```mermaid
graph TB
    subgraph browser [Browser Access]
        WebUI[Web Interface]
    end
    
    subgraph k8s [Kubernetes Cluster]
        subgraph ragns [rag-system namespace]
            RAGPod[RAG Application Pod]
            RAGService[RAG Service]
        end
        
        subgraph otelns [otel-demo namespace]
            DDAgent[Datadog Agent]
        end
    end
    
    subgraph external [External Services]
        OpenAI[OpenAI API]
        DatadogCloud[Datadog Cloud]
    end
    
    WebUI -->|NodePort/Port-forward| RAGService
    RAGService --> RAGPod
    RAGPod -->|API calls| OpenAI
    RAGPod -->|Traces/metrics| DDAgent
    DDAgent -->|Observability| DatadogCloud
```

## 🚀 Quick Start

### Prerequisites

- Kubernetes cluster (Docker Desktop recommended for local development)
- kubectl configured
- Datadog Agent deployed in cluster
- OpenAI API key

### 1. Deploy to Kubernetes

```bash
# Clone the repository
git clone <your-repo-url>
cd rag-k8s-demo

# Create namespace and deploy
kubectl apply -f k8s/

# Wait for deployment
kubectl wait --for=condition=available --timeout=300s deployment/rag-app -n rag-system
```

### 2. Access the Application

```bash
# Port forward to access locally
kubectl port-forward svc/rag-service 8080:80 -n rag-system

# Or use NodePort (if configured)
# Access via http://localhost:30080
```

### 3. Test the RAG System

```bash
# Health check
curl http://localhost:8080/health

# Ask a question
curl -X POST http://localhost:8080/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I reset my password?", "top_k": 4}'
```

## 📊 Datadog Observability

This project showcases comprehensive LLM observability:

### Traces Captured
- **RAG Pipeline**: Complete workflow from question to answer
- **Embedding Generation**: OpenAI embedding API calls with token usage
- **Answer Generation**: GPT completions with cost tracking
- **Cross-Service**: Correlation between frontend and backend operations

### Metrics Available
- **Token Usage**: Prompt, completion, and total tokens per request
- **Cost Tracking**: Real-time OpenAI API cost analysis
- **Performance**: Latency breakdown across RAG components
- **Error Rates**: Failed requests and retry patterns

### Dashboard Highlights
- LLM cost and usage trends
- RAG system performance metrics
- Question types and patterns analysis
- System health and availability

## 🛠️ Development

### Local Development

```bash
# Set up virtual environment
cd app
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your OpenAI API key and Datadog settings

# Run locally
python run_server.py
```

### Building Container

```bash
# Build the Docker image
docker build -t rag-k8s-demo:latest .

# Test locally
docker run -p 8080:8000 \
  -e OPENAI_API_KEY=your-key \
  -e DD_API_KEY=your-dd-key \
  rag-k8s-demo:latest
```

## 📁 Project Structure

```
rag-k8s-demo/
├── README.md                 # This file
├── Dockerfile                # Container configuration  
├── .gitignore               # Git ignore rules
├── .github/
│   └── workflows/
│       └── ci.yml           # CI/CD pipeline
├── app/
│   ├── api_server.py        # FastAPI web server
│   ├── rag_core.py          # RAG implementation
│   ├── run_server.py        # Application entrypoint
│   ├── requirements.txt     # Python dependencies
│   └── faqs/               # FAQ document corpus
│       ├── faq_auth.md
│       ├── faq_employee.md
│       └── ...
├── k8s/
│   ├── namespace.yaml       # Kubernetes namespace
│   ├── deployment.yaml      # Application deployment
│   ├── service.yaml         # Service configuration
│   └── configmap.yaml       # Configuration management
└── docs/
    └── SETUP.md            # Detailed setup instructions
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key (required) | - |
| `DD_API_KEY` | Datadog API key | - |
| `DD_SITE` | Datadog site | `datadoghq.com` |
| `DD_ENV` | Environment name | `development` |
| `FAQ_DIR` | FAQ documents directory | `faqs` |
| `LLM_MODEL` | OpenAI model | `gpt-3.5-turbo` |
| `EMBED_MODEL` | Embedding model | `text-embedding-ada-002` |

### Kubernetes Resources

- **Namespace**: `rag-system` (isolated deployment)
- **CPU**: 500m request, 1000m limit
- **Memory**: 512Mi request, 1Gi limit
- **Storage**: FAQ documents via ConfigMap

## 🧪 Example Queries

Try these questions to see the RAG system in action:

- "How do I reset my password?"
- "What is the unlimited PTO policy?"
- "How do I enable SSO authentication?"
- "What software can I install on my laptop?"
- "How do I get IT support?"

## 📈 Monitoring & Alerts

### Key Metrics to Monitor
- Response time (target: <2s for 95th percentile)
- Token usage and costs
- Error rates (target: <1%)
- System resource utilization

### Recommended Alerts
- High response latency (>5s)
- Elevated error rates (>5%)
- OpenAI API failures
- Resource exhaustion

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

For questions or support:
- Create an [Issue](../../issues)
- Check the [Documentation](docs/)
- Review [Setup Guide](docs/SETUP.md)

---

Built with ❤️ by the Datadog team for enterprise AI observability demonstrations.
