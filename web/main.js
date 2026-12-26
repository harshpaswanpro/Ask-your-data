import { play } from './case.js'
import { archive, MAX } from './scene.js'
import { ask, fmt } from './ask.js'
const TRY = ['Which damage has the most fraud?', 'How many claims in each state?', 'Average claim amount by type', 'Fraud by car brand', 'Average claim by time of day', 'Fraud rate by age', 'Delete all claims'], bars = r => ({ bars: r.rows.slice(0, MAX).map(x => x.v), hot: 0 })
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), dam = ask('fraud by damage'), st = ask('how many claims by state'), typ = ask('average amount by type'), age = ask('fraud by age')
play({
  repo: 'Ask-your-data', world: archive, look: { exposure: .82, bloom: .06, threshold: 1.9, vignette: .3 }, env: .45, bakeAt: [0, 2, 1.5], first: { ...bars(st), now: true }, replay: 'Ask a question', free: .8,
  views: { intro: t => t ? [[0, 2.7, 6.6], [0, .5, 0], 56] : [[-.2, 2.35, 5.5], [-1.35, 1.35, 0], 50], play: t => t ? [[0, 3, 6.4], [0, -.2, 0], 58] : [[-.55, 2.5, 5.2], [1.15, 1.2, 0], 50], story: t => t ? [[0, 2.8, 6.2], [0, 0, 0], 56] : [[0, 2.35, 5.2], [1.45, 1.3, 0], 50] },
  game(api) {
    const e = api.html(`<form id="f"><input id="qq" autocomplete="off" aria-label="Your question" placeholder="Type a question" maxlength="120"><button class="go">Ask</button></form><div id="tr">${TRY.map((t, i) => `<button type="button" class="chip" data-i="${i}">${t}</button>`).join('')}</div><div id="an" aria-live="polite"></div>`), Q = e.querySelector('#qq'), A = e.querySelector('#an')
    const go = q => { if (!q.trim()) return; const r = ask(q); if (r.no) { api.snd.tone([240, 200]); A.innerHTML = `<p class="no">${esc(r.no)}</p>`; api.say(/only read/.test(r.no) ? 'Refused' : 'Not sure', '1,000 claims, and all of them still here.'); return } api.snd.tone([520, 660], 'triangle', .07, .08, .2); api.set(bars(r)); const m = r.rows[0].v; api.say(r.title, `${esc(r.rows[0].name)} comes first, with ${fmt(r.unit, m)}.`); A.innerHTML = `<div class="tb">${r.rows.slice(0, 7).map((x, i) => `<div class="bar ${i ? '' : 'mine'}"><span>${esc(x.name)}</span><i><u style="width:${100 * x.v / m}%"></u></i><b>${fmt(r.unit, x.v)}</b></div>`).join('')}</div><pre>${r.sql}</pre>` }
    e.querySelector('#f').onsubmit = ev => { ev.preventDefault(); go(Q.value) }; e.querySelectorAll('.chip').forEach(b => b.onclick = () => { Q.value = TRY[b.dataset.i]; go(Q.value) })
    api.say('Ask the archive', 'It holds 1,000 car insurance claims. Type a question or pick one.'); api.acts([['How it answers', api.story]], false); if (innerWidth > 820) Q.focus({ preventScroll: true })
  },
  steps: [
    ['0', 'lines of SQL for you to write', 'You ask in your own words. The archive finds what to measure and how to group it, writes one query, and shows you that query. You can check every answer.', { ...bars(st) }],
    ['60.5%', 'of claims with major damage are marked as fraud', 'One question, one answer. For every other kind of damage it is between 7% and 13%. An investigator could start tomorrow.', { ...bars(dam) }],
    ['4 locks', 'keep the data safe', 'Words like “delete” are refused. Column names come from a fixed list. The database opens as read only. And the database itself blocks everything except reading.', { ...bars(typ) }],
    ['54', 'tests, and some of them attack it', 'One test swaps in a fake AI that answers with “DROP TABLE claims”. The table still has 1,000 rows. So a real language model could be added later behind the same locks.', { ...bars(age) }],
    ['No idea', 'is a good answer too', 'It knows a small set of words and groups by one thing at a time. When it does not understand, it says so and gives an example. A wrong chart with a confident title is worse.', { ...bars(ask('average claim by time of day')) }]]
})
