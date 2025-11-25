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

function connectWebSocket(conversationId) {
    if (ws) {
        ws.close();
    }

    ws = new WebSocket(`${WS_BASE_URL}/ws/${conversationId}`);

    ws.onopen = () => {
        statusIndicator.textContent = 'Connected';
        statusIndicator.className = 'status connected';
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
        statusIndicator.textContent = 'Disconnected';
        statusIndicator.className = 'status disconnected';
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        statusIndicator.textContent = 'Error';
        statusIndicator.className = 'status disconnected';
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
