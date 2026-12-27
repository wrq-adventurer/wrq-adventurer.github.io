---
title: "投喂"
date: 2026-12-26
hideMeta: true
ShowToc: false
---

<div class="src-hero">
<div class="src-hero-label">投喂日报</div>
<p>日报推什么由品味宪章决定。想纠偏就投喂一句，例如「多推 Agent 工程落地，少推跑分」「量子位太水了，降权」「加上某某博主」。写完点按钮，会打开 GitHub 新建一条记录，助手看到后改宪章，次日生效。也可以直接在聊天里跟助手说，效果一样。</p>
<textarea id="feed-text" rows="4" placeholder="例如：多推推理成本和真实账单，少推厂商通稿"></textarea>
<button id="feed-btn" class="src-add-btn">投喂给日报</button>
</div>

<style>
.src-hero{border:1px solid var(--border);border-radius:12px;background:var(--entry);padding:20px 22px;margin:8px 0}
.src-hero-label{font-size:14px;font-weight:700;letter-spacing:1.5px;color:var(--primary);margin-bottom:10px}
.src-hero p{margin:0 0 14px;line-height:1.8;color:var(--primary)}
#feed-text{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:8px;border:1px solid var(--border);background:var(--theme);color:var(--primary);font-size:14px;line-height:1.7;resize:vertical}
#feed-text:focus{outline:none;border-color:var(--secondary)}
.src-add-btn{margin-top:12px;padding:9px 22px;border:1px solid var(--primary);border-radius:8px;background:var(--primary);color:var(--theme);font-size:14px;font-weight:600;cursor:pointer}
</style>
<script>
document.getElementById('feed-btn').onclick = function () {
  var t = document.getElementById('feed-text').value.trim();
  if (!t) { alert('先写一句想看什么 / 不想看什么'); return; }
  var url = 'https://github.com/wrq-adventurer/wrq-adventurer.github.io/issues/new?title=' +
    encodeURIComponent('投喂：' + t.slice(0, 40)) + '&body=' + encodeURIComponent(t);
  window.open(url, '_blank');
};
</script>
