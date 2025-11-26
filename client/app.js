const API_BASE_URL = 'http://localhost:8000';
const WS_BASE_URL = 'ws://localhost:8000';

const chatArea = document.getElementById('chat-area');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat-btn');
const statusIndicator = document.getElementById('status-indicator');

let currentConversationId = null;
let ws = null;
let currentAiMessageDiv = null;

// Event Listeners
newChatBtn.addEventListener('click', startNewConversation);
sendBtn.addEventListener('click', sendMessage);
messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

async function startNewConversation() {
    try {
        const response = await fetch(`${API_BASE_URL}/conversations`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
        });

        if (!response.ok) {
            throw new Error('Failed to create conversation');
        }

        const data = await response.json();
        currentConversationId = data.conversation_id;
        loadConversations();

        // Clear chat area
        chatArea.innerHTML = '';
        appendSystemMessage('Conversation started.');

        // Connect WebSocket
        connectWebSocket(currentConversationId);

        // Enable input
        messageInput.disabled = false;
        sendBtn.disabled = false;
        messageInput.focus();

    } catch (error) {
        console.error('Error starting conversation:', error);
        alert('Failed to start conversation. Is the API running?');
    }
}

async function loadConversations() {
    try {
        const response = await fetch(`${API_BASE_URL}/conversations`);
        if (response.ok) {
            const conversations = await response.json();
            const historyList = document.querySelector('.history-list');
            historyList.innerHTML = '';
            conversations.forEach(conv => {
                const item = document.createElement('div');
                item.className = 'history-item';
                item.textContent = conv.title || 'New Chat';
                if (conv.conversation_id === currentConversationId) {
                    item.classList.add('active');
                }
                item.onclick = () => loadConversation(conv.conversation_id);
                historyList.appendChild(item);
            });
        }
    } catch (e) {
        console.error("Failed to load conversations", e);
    }
}

async function loadConversation(conversationId) {
    if (currentConversationId === conversationId) return;

    currentConversationId = conversationId;

    // Update UI active state
    document.querySelectorAll('.history-item').forEach(item => {
        item.classList.remove('active');
        // Simple check, in real app use ID
        if (item.textContent === (conversationId)) item.classList.add('active');
    });

    // Clear chat area
    chatArea.innerHTML = '';

    // Fetch history
    try {
        const response = await fetch(`${API_BASE_URL}/conversations/${conversationId}/history`);
        if (response.ok) {
            const data = await response.json();
            data.messages.forEach(msg => {
                if (msg.role === 'user' || msg.role === 'ai') {
                    appendMessage(msg.role, msg.content);
                }
            });
        }
    } catch (e) {
        console.error("Failed to load history", e);
    }

    // Connect WebSocket
    connectWebSocket(currentConversationId);

    // Enable input
    messageInput.disabled = false;
    sendBtn.disabled = false;
    messageInput.focus();
}

// Load conversations on start
loadConversations();

function connectWebSocket(conversationId) {
    if (ws) {
        ws.close();
    }

    ws = new WebSocket(`${WS_BASE_URL}/ws/${conversationId}`);

    const statusDot = statusIndicator.querySelector('.status-dot');
    const statusText = statusIndicator.querySelector('.status-text');

    ws.onopen = () => {
        if (statusText) statusText.textContent = 'Connected';
        if (statusDot) statusDot.classList.add('connected');
    };

    ws.onmessage = (event) => {
        try {
            const message = JSON.parse(event.data);
            handleWebSocketMessage(message);
        } catch (e) {
            console.error('Error parsing WS message:', e);
        }
    };

    ws.onclose = () => {
        if (statusText) statusText.textContent = 'Disconnected';
        if (statusDot) statusDot.classList.remove('connected');
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        if (statusText) statusText.textContent = 'Error';
        if (statusDot) statusDot.classList.remove('connected');
    };
}

function handleWebSocketMessage(message) {
    if (message.type === 'token') {
        // If we don't have a current AI message bubble or the last one was "done", create new
        if (!currentAiMessageDiv) {
            currentAiMessageDiv = createMessageBubble('ai');
        }

        const contentSpan = currentAiMessageDiv.querySelector('.content');
        contentSpan.textContent += message.payload.content;
        scrollToBottom();
    } else if (message.type === 'reasoning') {
        // Handle reasoning events
        if (!currentAiMessageDiv) {
            currentAiMessageDiv = createMessageBubble('ai');
        }

        let reasoningContainer = currentAiMessageDiv.querySelector('.reasoning-container');
        if (!reasoningContainer) {
            reasoningContainer = document.createElement('div');
            reasoningContainer.className = 'reasoning-container';
            // Styling for the container
            Object.assign(reasoningContainer.style, {
                fontSize: '0.85em',
                color: '#555',
                backgroundColor: '#f9f9f9',
                border: '1px solid #e0e0e0',
                borderRadius: '6px',
                padding: '8px',
                marginBottom: '10px',
                cursor: 'pointer',
                position: 'relative',
                transition: 'all 0.2s ease'
            });

            // Latest thought element
            const latestThought = document.createElement('div');
            latestThought.className = 'reasoning-latest';
            latestThought.style.display = 'flex';
            latestThought.style.alignItems = 'center';
            latestThought.style.gap = '8px';
            latestThought.innerHTML = '<span>🤔 Thinking...</span>';
            reasoningContainer.appendChild(latestThought);

            // Full history element (hidden by default)
            const historyDiv = document.createElement('div');
            historyDiv.className = 'reasoning-history';
            Object.assign(historyDiv.style, {
                display: 'none',
                marginTop: '8px',
                paddingTop: '8px',
                borderTop: '1px solid #eee',
                maxHeight: '200px',
                overflowY: 'auto',
                whiteSpace: 'pre-wrap'
            });
            reasoningContainer.appendChild(historyDiv);

            // Hover effects
            reasoningContainer.addEventListener('mouseenter', () => {
                historyDiv.style.display = 'block';
                reasoningContainer.style.boxShadow = '0 2px 8px rgba(0,0,0,0.1)';
            });
            reasoningContainer.addEventListener('mouseleave', () => {
                historyDiv.style.display = 'none';
                reasoningContainer.style.boxShadow = 'none';
            });

            // Insert before content
            const contentSpan = currentAiMessageDiv.querySelector('.content');
            currentAiMessageDiv.insertBefore(reasoningContainer, contentSpan);
        }

        const step = message.payload.step;
        const details = message.payload.details;
        const timestamp = new Date().toLocaleTimeString();

        // Update latest
        const latestThought = reasoningContainer.querySelector('.reasoning-latest');
        latestThought.innerHTML = `<span style="font-weight:600">[${step}]</span> <span>${details}</span>`;

        // Append to history
        const historyDiv = reasoningContainer.querySelector('.reasoning-history');
        const line = document.createElement('div');
        line.style.marginBottom = '4px';
        line.innerHTML = `<span style="color:#888; font-size:0.9em">${timestamp}</span> <strong>[${step}]</strong> ${details}`;
        historyDiv.appendChild(line);

        // Auto-scroll history
        historyDiv.scrollTop = historyDiv.scrollHeight;

        scrollToBottom();

    } else if (message.type === 'error') {
        appendSystemMessage(`Error: ${message.payload.message}`);
    }
    // Handle other types like 'tool_start' if needed
}

async function sendMessage() {
    const content = messageInput.value.trim();
    if (!content || !currentConversationId) return;

    // Optimistic update
    appendMessage('user', content);
    messageInput.value = '';

    // Reset AI bubble for next response
    currentAiMessageDiv = null;

    try {
        const response = await fetch(`${API_BASE_URL}/conversations/${currentConversationId}/messages`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                content: content,
                role: 'user'
            })
        });

        if (!response.ok) {
            throw new Error('Failed to send message');
        }
    } catch (error) {
        console.error('Error sending message:', error);
        appendSystemMessage('Failed to send message.');
    }
}

function appendMessage(role, content) {
    const div = createMessageBubble(role);
    div.querySelector('.content').textContent = content;
    scrollToBottom();
    return div;
}

function createMessageBubble(role) {
    const div = document.createElement('div');
    div.className = `message ${role}`;

    const content = document.createElement('span');
    content.className = 'content';
    div.appendChild(content);

    chatArea.appendChild(div);
    return div;
}

function appendSystemMessage(text) {
    const div = document.createElement('div');
    div.style.textAlign = 'center';
    div.style.color = '#6b7280';
    div.style.fontSize = '0.875rem';
    div.style.margin = '0.5rem 0';
    div.textContent = text;
    chatArea.appendChild(div);
    scrollToBottom();
}

function scrollToBottom() {
    chatArea.scrollTop = chatArea.scrollHeight;
}
