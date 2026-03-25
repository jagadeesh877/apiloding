const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const suggestions = document.getElementById('suggestions');

const uploadBtn = document.getElementById('upload-btn');
const imageInput = document.getElementById('image-input');
const imagePreviewContainer = document.getElementById('image-preview-container');
const imagePreview = document.getElementById('image-preview');
const removeImageBtn = document.getElementById('remove-image');

let selectedImageBase64 = null;

// Event Listeners
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

uploadBtn.addEventListener('click', () => imageInput.click());

imageInput.addEventListener('change', () => {
    const file = imageInput.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = (e) => {
            selectedImageBase64 = e.target.result;
            imagePreview.src = selectedImageBase64;
            imagePreviewContainer.style.display = 'block';
            uploadBtn.classList.add('active');
        };
        reader.readAsDataURL(file);
    }
});

removeImageBtn.addEventListener('click', () => {
    selectedImageBase64 = null;
    imagePreview.src = '';
    imagePreviewContainer.style.display = 'none';
    imageInput.value = '';
    uploadBtn.classList.remove('active');
});

// Suggestion chips
suggestions.addEventListener('click', (e) => {
    if (e.target.classList.contains('suggestion-chip')) {
        userInput.value = e.target.innerText;
        sendMessage();
    }
});

function getTime() {
    const now = new Date();
    return now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Custom renderer for code blocks
const renderer = new marked.Renderer();

renderer.code = function(argsOrCode, language) {
    let code = argsOrCode;
    let lang = language;

    // Support for newer marked.js versions (v12.x+)
    if (typeof argsOrCode === 'object') {
        code = argsOrCode.text || JSON.stringify(argsOrCode);
        lang = argsOrCode.lang || language;
    }
    
    lang = lang || 'text';
    code = code || '';
    let highlightedCode;
    
    try {
        if (lang && hljs.getLanguage(lang)) {
            highlightedCode = hljs.highlight(code, { language: lang }).value;
        } else {
            highlightedCode = hljs.highlightAuto(code).value;
        }
    } catch (e) {
        highlightedCode = code; // Fallback to plain code
    }
    
    return `
        <div class="code-container">
            <div class="code-header">
                <span class="code-lang">${lang}</span>
                <div class="code-actions">
                    <button class="code-action-btn copy-btn" data-code="${btoa(unescape(encodeURIComponent(code)))}">
                        <i class="fa-regular fa-copy"></i> Copy
                    </button>
                    <button class="code-action-btn run-btn">
                        <i class="fa-solid fa-play"></i> Run
                    </button>
                </div>
            </div>
            <pre><code class="hljs language-${lang}">${highlightedCode}</code></pre>
        </div>
    `;
};

marked.use({ renderer, breaks: true, gfm: true });

function appendMessage(role, text, type = 'text', imageUrl = null) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}-message animate-fade-in`;
    
    let content = '';
    if (role === 'user') {
        content = text;
    } else {
        if (type === 'image') {
            content = `
                <div class="message-text">${text}</div>
                <div class="generated-image-container">
                    <img src="${imageUrl}" alt="Generated Image" class="generated-image" loading="lazy">
                    <div class="image-overlay">
                        <button class="code-action-btn" onclick="window.open('${imageUrl}', '_blank')">
                            <i class="fa-solid fa-expand"></i> View Full
                        </button>
                    </div>
                </div>
            `;
        } else {
            content = marked.parse(text);
        }
    }
    
    msgDiv.innerHTML = `
        <div class="message-content">
            ${role === 'user' && imageUrl ? `<img src="${imageUrl}" class="user-attached-image" style="max-width: 100%; border-radius: 12px; margin-bottom: 8px; display: block;">` : ''}
            ${content}
            <span class="timestamp">${getTime()}</span>
        </div>
    `;
    
    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // Attach listeners to new elements if it's a bot message
    if (role === 'bot') {
        attachCodeListeners(msgDiv);
    }
}

function attachCodeListeners(container) {
    // Copy functionality
    container.querySelectorAll('.copy-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const base64Code = btn.getAttribute('data-code');
            const code = decodeURIComponent(escape(atob(base64Code)));
            
            navigator.clipboard.writeText(code).then(() => {
                const originalText = btn.innerHTML;
                btn.innerHTML = '<i class="fa-solid fa-check"></i> Copied!';
                btn.style.color = '#10b981';
                setTimeout(() => {
                    btn.innerHTML = originalText;
                    btn.style.color = '';
                }, 2000);
            });
        });
    });

    // Run functionality (placeholder)
    container.querySelectorAll('.run-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const lang = btn.closest('.code-container').querySelector('.code-lang').innerText.toLowerCase();
            const originalText = btn.innerHTML;
            
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Running...';
            
            setTimeout(() => {
                btn.innerHTML = originalText;
                alert(`Run feature for ${lang} is coming soon! For now, you can copy and paste this into your local codespace.`);
            }, 1500);
        });
    });
}

function showTyping() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'typing bot-message animate-fade-in';
    typingDiv.id = 'typing-indicator';
    typingDiv.innerHTML = `
        <div class="dot"></div>
        <div class="dot"></div>
        <div class="dot"></div>
    `;
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTyping() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) typingIndicator.remove();
}

async function sendMessage() {
    const message = userInput.value.trim();
    if (!message) return;

    userInput.value = '';
    userInput.value = '';
    appendMessage('user', message, 'text', selectedImageBase64);

    showTyping();

    try {
        const response = await fetch('http://127.0.0.1:5000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                message,
                image: selectedImageBase64 
            })
        });

        // Clear image after sending
        if (selectedImageBase64) {
            removeImageBtn.click();
        }

        const data = await response.json();
        
        removeTyping();
        
        // Handle the new response format
        const botText = data.response || data.reply || "";
        const type = data.type || 'text';
        const url = data.url || null;
        
        appendMessage('bot', botText, type, url);
    } catch (error) {
        console.error('Error:', error);
        removeTyping();
        appendMessage('bot', "I'm sorry, I'm having trouble connecting to the server. Is the Flask app running?");
    }
}
