// popup.js
const backendUrl = 'http://localhost:8000/check'; // update if different

document.addEventListener('DOMContentLoaded', async () => {
    const status = document.getElementById('status');
    const titleEl = document.getElementById('title');
    const snippetEl = document.getElementById('snippet');
    const resultEl = document.getElementById('result');
    const verdictEl = document.getElementById('verdict');
    const explainEl = document.getElementById('explain');
    const matchesEl = document.getElementById('matches');
    const checkBtn = document.getElementById('checkBtn');

    chrome.storage.local.get('currentArticle', (data) => {
        const art = data.currentArticle || { title: '', body: '', url: '' };
        if (!art.body) {
            status.innerText = 'No article content found on this page.';
            checkBtn.disabled = true;
        } else {
            status.style.display = 'none';
            titleEl.innerText = art.title;
            snippetEl.innerText = art.body.slice(0, 800) + (art.body.length > 800 ? '...' : '');
            checkBtn.disabled = false;
            checkBtn.onclick = () => performCheck(art);
        }
    });

    async function performCheck(article) {
        checkBtn.disabled = true;
        verdictEl.innerText = 'Analyzing...';
        resultEl.style.display = 'block';
        explainEl.innerText = '';
        matchesEl.innerText = '';

        try {
            const resp = await fetch(backendUrl, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title: article.title, body: article.body, url: article.url })
            });
            const data = await resp.json();
            verdictEl.innerText = `${data.label} (score: ${data.score.toFixed(2)})`;
            explainEl.innerText = data.explanation || '';
            if (data.matched_claims && data.matched_claims.length) {
                matchesEl.innerHTML = `<strong>Similar fact-checks:</strong><ul>` +
                    data.matched_claims.map(c => `<li><strong>${c.claim}</strong> — ${c.label} (${(c.similarity * 100).toFixed(1)}%)</li>`).join('') +
                    `</ul>`;
            }
        } catch (e) {
            verdictEl.innerText = 'Error: ' + e.message;
        } finally {
            checkBtn.disabled = false;
        }
    }
});
