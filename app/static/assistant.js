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

    function appendInlineMarkdown(parent, text) {
        const pattern = /\*\*(.+?)\*\*|__(.+?)__|`([^`]+)`/g;
        let cursor = 0;
        let match;
        while ((match = pattern.exec(text)) !== null) {
            parent.append(document.createTextNode(text.slice(cursor, match.index)));
            const node = document.createElement(match[3] ? 'code' : 'strong');
            node.textContent = match[3] || match[1] || match[2];
            parent.append(node);
            cursor = pattern.lastIndex;
        }
        parent.append(document.createTextNode(text.slice(cursor)));
    }

    function renderAssistantMarkdown(parent, text) {
        const lines = text.replace(/\\([*_#])/g, '$1').split(/\r?\n/);
        let paragraph = [];
        let list = null;
        const flushParagraph = () => {
            if (!paragraph.length) return;
            const p = document.createElement('p');
            appendInlineMarkdown(p, paragraph.join(' '));
            parent.append(p);
            paragraph = [];
        };
        const closeList = () => {
            if (!list) return;
            parent.append(list);
            list = null;
        };

        lines.forEach((rawLine) => {
            const line = rawLine.trim();
            if (!line) {
                flushParagraph();
                closeList();
                return;
            }
            const heading = line.match(/^#{1,3}\s+(.+)$/);
            const ordered = line.match(/^\d+[.)]\s+(.+)$/);
            const unordered = line.match(/^[-*•]\s+(.+)$/);
            if (heading) {
                flushParagraph(); closeList();
                const h = document.createElement(heading[0].startsWith('# ') ? 'h3' : 'h4');
                appendInlineMarkdown(h, heading[1]);
                parent.append(h);
            } else if (ordered || unordered) {
                flushParagraph();
                const type = ordered ? 'ol' : 'ul';
                if (!list || list.tagName.toLowerCase() !== type) {
                    closeList();
                    list = document.createElement(type);
                }
                const item = document.createElement('li');
                appendInlineMarkdown(item, (ordered || unordered)[1]);
                list.append(item);
            } else {
                closeList();
                paragraph.push(line);
            }
        });
        flushParagraph();
        closeList();
    }

    function addMessage(text, kind) {
        const welcome = messages.querySelector('.chat-welcome');
        if (welcome) welcome.remove();
        const bubble = document.createElement('div');
        bubble.className = `chat-message ${kind}`;
        if (kind === 'assistant') renderAssistantMarkdown(bubble, text);
        else bubble.textContent = text;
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
