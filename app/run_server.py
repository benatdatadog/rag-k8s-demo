#!/usr/bin/env python3
"""
Script to run the RAG API server with proper environment loading.
"""
import os
from pathlib import Path

# Load environment variables from .env file
dotenv_loaded = False
print(f"-------------------------------------------------")

try:
    from dotenv import load_dotenv
    env_file = Path(__file__).parent / '.env'
    if env_file.exists():
        load_dotenv(env_file, override=True)
        dotenv_loaded = True
        print(f"✅ Loaded configuration from {env_file}")
    else:
        print("⚠️  No .env file found - using system environment variables")
except ImportError:
    print("⚠️  python-dotenv not installed - using system environment variables")

# Validate required configuration
api_key = os.getenv("OPENAI_API_KEY")
if not api_key or api_key == "your-actual-api-key-here":
    print("❌ OPENAI_API_KEY not set or still using placeholder!")
    print("   Please edit .env file and set your real OpenAI API key")
    exit(1)

print(f"✅ API key configured (starts with: {api_key[:10]}...)")
print(f"📁 FAQ Directory: {os.getenv('FAQ_DIR', 'faqs')}")
print(f"🤖 LLM Model: {os.getenv('LLM_MODEL', 'gpt-3.5-turbo')}")
print(f"🔍 Embedding Model: {os.getenv('EMBED_MODEL', 'text-embedding-ada-002')}")

# Configure Datadog LLM Observability
def setup_datadog():
    """Configure Datadog LLM observability with proper error handling."""
    dd_api_key = os.getenv("DD_API_KEY")
    
    if not dd_api_key or dd_api_key == "your-datadog-api-key":
        print("📊 Datadog LLM Observability: DISABLED (no DD_API_KEY)")
        print("   💡 To enable, add to your .env file:")
        print("      DD_API_KEY=your-datadog-api-key")
        print("      DD_SITE=datadoghq.com")
        print("      DD_ENV=development")
        # Explicitly disable to prevent connection attempts
        os.environ["DD_TRACE_ENABLED"] = "false"
        return False
    
    try:
        print("📊 Datadog LLM Observability: ENABLED")
        
        # Set up environment variables for LLM observability
        os.environ.setdefault("DD_LLMOBS_ENABLED", "true")
        os.environ.setdefault("DD_LLMOBS_ML_APP", "rag-system")
        os.environ.setdefault("DD_SERVICE", "rag-api-prototype")
        os.environ.setdefault("DD_ENV", os.getenv("DD_ENV", "development"))
        os.environ.setdefault("DD_VERSION", "1.0.0")
        
        # Check if Datadog Agent is running on port 8126
        import socket
        
        def check_agent_connection():
            # Check localhost:8126 (local agent)
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                if sock.connect_ex(('localhost', 8126)) == 0:
                    sock.close()
                    return "localhost:8126"
            except:
                pass
            
            # Check for Kubernetes Datadog Agent
            try:
                import subprocess
                result = subprocess.run(['kubectl', 'get', 'pods', '-A'], 
                                      capture_output=True, text=True, timeout=3)
                if 'datadog-agent' in result.stdout:
                    return "kubernetes-cluster"
            except:
                pass
                
            return False
        
        agent_location = check_agent_connection()
        if not agent_location:
            print("   ⚠️ No Datadog Agent detected")
            print("   💡 Install Datadog Agent or disable tracing")
            print("      macOS: brew install --cask datadog-agent")
            print("      Kubernetes: kubectl apply -f datadog-agent.yaml")
            print("      Or set: DD_TRACE_ENABLED=false in .env")
            # Disable tracing to prevent connection errors
            os.environ["DD_TRACE_ENABLED"] = "false"
            return False
        elif agent_location == "kubernetes-cluster":
            print("   ✅ Datadog Agent found in Kubernetes cluster")
            print("   🔧 Configuring ddtrace for K8s environment...")
            
            # Configure for K8s environment - need port forwarding for host access
            try:
                import subprocess
                
                # Check if port forward is already running
                port_check = subprocess.run([
                    'lsof', '-i', ':8126'
                ], capture_output=True, text=True)
                
                if port_check.returncode == 0 and 'kubectl' in port_check.stdout:
                    print("   ✅ Port forward already active on localhost:8126")
                    os.environ["DD_AGENT_HOST"] = "localhost"
                    os.environ["DD_TRACE_AGENT_PORT"] = "8126"
                else:
                    print("   ⚠️ K8s service needs port forwarding to host machine")
                    print("   💡 Run this in a separate terminal:")
                    print("      kubectl port-forward svc/datadog-agent 8126:8126 -n otel-demo")
                    print("   🔄 Attempting auto port-forward...")
                    
                    # Try to start port forward in background
                    try:
                        import threading
                        def start_port_forward():
                            subprocess.run([
                                'kubectl', 'port-forward', 'svc/datadog-agent', 
                                '8126:8126', '-n', 'otel-demo'
                            ], capture_output=True)
                        
                        # Start port forward in background thread
                        pf_thread = threading.Thread(target=start_port_forward, daemon=True)
                        pf_thread.start()
                        
                        # Wait a moment for port forward to establish
                        import time
                        time.sleep(2)
                        
                        # Test connection
                        test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        test_sock.settimeout(1)
                        if test_sock.connect_ex(('localhost', 8126)) == 0:
                            test_sock.close()
                            print("   ✅ Auto port-forward successful")
                            os.environ["DD_AGENT_HOST"] = "localhost"
                            os.environ["DD_TRACE_AGENT_PORT"] = "8126"
                        else:
                            raise Exception("Port forward failed")
                            
                    except Exception as pf_error:
                        print(f"   ❌ Auto port-forward failed: {pf_error}")
                        print("   🔧 Manual setup required - see instructions above")
                        # Disable tracing to prevent timeout errors
                        os.environ["DD_TRACE_ENABLED"] = "false"
                        return False
                        
            except Exception as e:
                print(f"   ⚠️ K8s setup failed: {e}")
                print("   💡 Disable tracing: DD_TRACE_ENABLED=false in .env")
                os.environ["DD_TRACE_ENABLED"] = "false"
                return False
        else:
            print(f"   ✅ Connected to Datadog Agent at {agent_location}")
        
        # Configure tracing
        from ddtrace.llmobs import LLMObs
        
        LLMObs.enable(
            service="rag-api-prototype",
            env=os.getenv("DD_ENV", "development"),
            api_key=dd_api_key,
            site=os.getenv("DD_SITE", "datadoghq.com"),
        )
        
        print("   ✅ Connected to Datadog Agent on localhost:8126")
        
        print("   ✅ LLM observability initialized successfully")
        return True
        
    except Exception as e:
        print(f"   ⚠️ Failed to initialize Datadog: {e}")
        print("   → Continuing without observability...")
        os.environ["DD_TRACE_ENABLED"] = "false"
        return False

# Set up Datadog if configured
datadog_enabled = setup_datadog()

# Start the server
if __name__ == "__main__":
    
    import uvicorn
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
