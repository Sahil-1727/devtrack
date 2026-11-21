(() => {
    const card = document.getElementById('career-assistant');
    const form = document.getElementById('assistant-form');
    if (!card || !form) return;

    const questionInput = document.getElementById('assistant-question');
    const consent = document.getElementById('assistant-consent');
    const messages = document.getElementById('chat-messages');
    const error = document.getElementById('assistant-error');
    const submit = form.querySelector('button[type="submit"]');
    const history = [];

    function addMessage(text, kind) {
        const welcome = messages.querySelector('.chat-welcome');
        if (welcome) welcome.remove();
        const bubble = document.createElement('div');
        bubble.className = `chat-message ${kind}`;
        bubble.textContent = text;
        messages.appendChild(bubble);
        messages.scrollTop = messages.scrollHeight;
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const question = questionInput.value.trim();
        if (!question || !consent.checked) {
            form.reportValidity();
            return;
        }
        error.hidden = true;
        submit.disabled = true;
        submit.textContent = 'Thinking…';
        try {
            const response = await fetch(card.dataset.endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': card.dataset.csrf,
                },
                credentials: 'same-origin',
                body: JSON.stringify({ question, consent: true, history: history.slice(-6) }),
            });
            let data;
            try {
                data = await response.json();
            } catch {
                throw new Error('Could not get an answer. Please try again.');
            }
            if (!response.ok) throw new Error(data.error || 'Could not get an answer. Please try again.');
            addMessage(question, 'user');
            addMessage(data.answer, 'assistant');
            if (data.used_model) {
                history.push({ role: 'user', content: question }, { role: 'assistant', content: data.answer });
            }
            questionInput.value = '';
        } catch (failure) {
            error.textContent = failure.message;
            error.hidden = false;
        } finally {
            submit.disabled = false;
            submit.textContent = 'Ask AI';
            questionInput.focus();
        }
    });

    card.querySelectorAll('[data-prompt]').forEach((button) => {
        button.addEventListener('click', () => {
            questionInput.value = button.dataset.prompt;
            questionInput.focus();
        });
    });
})();
