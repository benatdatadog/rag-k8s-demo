
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from rag_core import ask_faq_core

app = FastAPI(title="FAQ RAG API", version="1.0.0")

class AskBody(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int = Field(4, ge=1, le=10)

@app.get("/", response_class=HTMLResponse)
def web_ui():
    """Simple web interface for the RAG system."""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>RAG System - FAQ Assistant</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                max-width: 800px; margin: 2rem auto; padding: 0 1rem; 
                background: #f8fafc; color: #1a202c;
            }
            .header { 
                text-align: center; margin-bottom: 2rem; 
                background: white; padding: 2rem; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            }
            .header h1 { color: #2d3748; margin: 0; }
            .header p { color: #718096; margin: 0.5rem 0 0 0; }
            .container { 
                background: white; padding: 2rem; border-radius: 12px; 
                box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 1rem;
            }
            .form-group { margin-bottom: 1.5rem; }
            label { display: block; margin-bottom: 0.5rem; font-weight: 600; color: #374151; }
            input, select, button { 
                width: 100%; padding: 0.75rem; border: 2px solid #e5e7eb; border-radius: 6px; 
                font-size: 1rem; transition: border-color 0.2s;
            }
            input:focus, select:focus { outline: none; border-color: #3b82f6; }
            button { 
                background: #3b82f6; color: white; border: none; cursor: pointer; font-weight: 600;
                transition: background-color 0.2s;
            }
            button:hover { background: #2563eb; }
            button:disabled { background: #9ca3af; cursor: not-allowed; }
            .result { 
                margin-top: 1.5rem; padding: 1rem; border-radius: 6px; 
                background: #f0f9ff; border-left: 4px solid #3b82f6;
            }
            .sources { 
                margin-top: 1rem; padding: 0.75rem; background: #f9fafb; border-radius: 6px; 
                font-size: 0.875rem; color: #6b7280;
            }
            .error { background: #fef2f2; border-left-color: #ef4444; color: #dc2626; }
            .loading { text-align: center; color: #6b7280; }
            .examples { 
                background: #fafafa; padding: 1.5rem; border-radius: 6px; margin-top: 1rem;
            }
            .examples h3 { margin: 0 0 1rem 0; color: #374151; }
            .example-btn { 
                display: inline-block; background: #e5e7eb; color: #374151; padding: 0.5rem 1rem; 
                border-radius: 20px; margin: 0.25rem; cursor: pointer; font-size: 0.875rem;
                border: none; transition: background-color 0.2s;
            }
            .example-btn:hover { background: #d1d5db; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🤖 FAQ Assistant</h1>
            <p>Ask questions about company policies, IT support, authentication, and employee benefits</p>
        </div>
        
        <div class="container">
            <form id="questionForm">
                <div class="form-group">
                    <label for="question">Your Question:</label>
                    <input 
                        type="text" 
                        id="question" 
                        name="question" 
                        placeholder="e.g., How do I reset my password?" 
                        required
                    >
                </div>
                
                <div class="form-group">
                    <label for="top_k">Number of sources to consider:</label>
                    <select id="top_k" name="top_k">
                        <option value="2">2 sources</option>
                        <option value="4" selected>4 sources</option>
                        <option value="6">6 sources</option>
                        <option value="8">8 sources</option>
                    </select>
                </div>
                
                <button type="submit" id="submitBtn">Ask Question</button>
            </form>
            
            <div id="result" style="display: none;"></div>
            
            <div class="examples">
                <h3>💡 Example Questions:</h3>
                <button class="example-btn" onclick="setQuestion('How do I reset my password?')">Password Reset</button>
                <button class="example-btn" onclick="setQuestion('What is the PTO policy?')">PTO Policy</button>
                <button class="example-btn" onclick="setQuestion('How do I enable SSO?')">SSO Setup</button>
                <button class="example-btn" onclick="setQuestion('How do I get IT support?')">IT Support</button>
                <button class="example-btn" onclick="setQuestion('What software can I install?')">Software Policy</button>
            </div>
        </div>
        
        <script>
            const form = document.getElementById('questionForm');
            const resultDiv = document.getElementById('result');
            const submitBtn = document.getElementById('submitBtn');
            
            function setQuestion(question) {
                document.getElementById('question').value = question;
                document.getElementById('question').focus();
            }
            
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                
                const question = document.getElementById('question').value;
                const top_k = parseInt(document.getElementById('top_k').value);
                
                if (!question.trim()) return;
                
                // Show loading state
                submitBtn.disabled = true;
                submitBtn.textContent = 'Thinking...';
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = '<div class="loading">🤔 Searching knowledge base and generating answer...</div>';
                
                try {
                    const response = await fetch('/ask', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ question, top_k })
                    });
                    
                    const data = await response.json();
                    
                    if (response.ok) {
                        resultDiv.innerHTML = `
                            <div class="result">
                                <strong>📝 Answer:</strong><br>
                                ${data.answer}
                                ${data.sources && data.sources.length > 0 ? `
                                    <div class="sources">
                                        <strong>📚 Sources:</strong> ${data.sources.join(', ')}
                                    </div>
                                ` : ''}
                            </div>
                        `;
                    } else {
                        resultDiv.innerHTML = `<div class="result error">❌ Error: ${data.detail}</div>`;
                    }
                } catch (error) {
                    resultDiv.innerHTML = `<div class="result error">❌ Connection error: ${error.message}</div>`;
                } finally {
                    submitBtn.disabled = false;
                    submitBtn.textContent = 'Ask Question';
                }
            });
        </script>
    </body>
    </html>
    """
    return html_content

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask")
def ask(body: AskBody):
    try:
        result = ask_faq_core(body.question.strip(), top_k=body.top_k)
        return {"answer": result["answer"], "sources": result["sources"]}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        # Don't leak internals
        raise HTTPException(status_code=500, detail="Internal error")
