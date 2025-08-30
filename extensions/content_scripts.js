// content_script.js
function extractArticle() {
    let title = document.querySelector('meta[property="og:title"]')?.content ||
        document.querySelector('title')?.innerText || '';
    // Heuristic selectors for body
    let possibleSelectors = [
        'article',
        'div[class*="article"]',
        'div[class*="news"]',
        'div[id*="article"]',
        'div[itemprop="articleBody"]',
        'main'
    ];
    let bodyText = '';
    for (const sel of possibleSelectors) {
        const el = document.querySelector(sel);
        if (el) {
            bodyText = el.innerText;
            if ((bodyText || '').length > 200) break;
        }
    }
    // fallback: collect <p> text
    if (!bodyText || bodyText.length < 200) {
        const ps = Array.from(document.querySelectorAll('p'));
        bodyText = ps.map(p => p.innerText).join('\n\n');
    }
    return { title: title.trim(), body: bodyText.trim(), url: location.href };
}

const article = extractArticle();
chrome.storage.local.set({ currentArticle: article });
