document.addEventListener('DOMContentLoaded', () => {
    const chatBox = document.getElementById('chat-box');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const statusDiv = document.getElementById('status');

    // --- State Management ---
    let loanApplicationState = {
        full_name: null,
        age: null,
        mobile_number: null,
        loan_amount: null,
        loan_purpose: null,
    };

    // --- API Endpoint ---
    const API_URL = 'http://127.0.0.1:8000/chat';

    // --- Functions ---
    const addMessage = (message, sender) => {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', `${sender}-message`);
        messageElement.textContent = message;
        chatBox.appendChild(messageElement);
        chatBox.scrollTop = chatBox.scrollHeight;
    };

    const updateFormDisplay = () => {
        for (const key in loanApplicationState) {
            const element = document.getElementById(`form-${key}`);
            if (element) {
                element.textContent = loanApplicationState[key] !== null ? loanApplicationState[key] : '...';
            }
        }
    };

    const setStatus = (message, isLoading = false) => {
        statusDiv.textContent = message;
        userInput.disabled = isLoading;
        sendBtn.disabled = isLoading;
        if(isLoading) {
            sendBtn.textContent = "Thinking...";
        } else {
            sendBtn.textContent = "Send";
        }
    };
    
    const sendMessage = async () => {
        const userMessage = userInput.value.trim();
        if (!userMessage) return;

        addMessage(userMessage, 'user');
        userInput.value = '';
        setStatus('AI is thinking...', true);

        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    user_message: userMessage,
                    current_state: loanApplicationState,
                }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            
            // Update state and display AI message
            loanApplicationState = data.updated_state;
            addMessage(data.ai_response, 'ai');
            
            // Update the form on the right
            updateFormDisplay();
            setStatus('Waiting for your input...', false);

        } catch (error) {
            console.error('Error:', error);
            addMessage('Sorry, something went wrong. Please try again.', 'ai');
            setStatus('Error! Please try again.', false);
        } finally {
            userInput.focus();
        }
    };

    // --- Event Listeners ---
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    // --- Initial AI Message ---
    const startConversation = () => {
        setStatus('Initializing...', true);
        // We send an initial message to get the first greeting from the AI
        sendMessage();
    };
    
    // Kickstart the conversation
    addMessage('Hello! I am SaralLoan Sahayak. To begin, please tell me your full name.', 'ai');
    setStatus('Waiting for your input...', false);
    userInput.focus();
});