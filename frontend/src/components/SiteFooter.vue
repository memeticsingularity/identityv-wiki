<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next'
const year = new Date().getFullYear()
</script>

<template>
  <footer class="site-footer">
    <div class="container">
      <div class="footer-top">
        <div class="footer-brand">
          <p class="eyebrow">NIGHTINGALE ARCHIVE</p>
          <h2 class="serif">在庄园的褶皱里，<br />重读每一段证词。</h2>
        </div>
        <div class="footer-links">
          <div>
            <p class="footer-label">浏览</p>
            <RouterLink to="/characters">人物索引</RouterLink>
            <RouterLink to="/npcs">NPC 图鉴</RouterLink>
            <RouterLink to="/role-days">角色日 / 纪念日</RouterLink>
            <RouterLink to="/gallery">时装与物品图鉴</RouterLink>
            <RouterLink to="/stories">剧情卷宗</RouterLink>
            <RouterLink to="/analysis">叙事分析</RouterLink>
            <RouterLink to="/graph">关系图谱</RouterLink>
          </div>
          <div>
            <p class="footer-label">关于</p>
            <RouterLink to="/about">来源与版权</RouterLink>
            <a href="https://wiki.biligame.com/dwrg/" target="_blank" rel="noreferrer">
              BWIKI <ArrowUpRight :size="11" />
            </a>
            <a href="https://id5.163.com/" target="_blank" rel="noreferrer">
              官方网站 <ArrowUpRight :size="11" />
            </a>
          </div>
        </div>
      </div>

      <div class="footer-bottom">
        <p>非官方、非商业同人资料站。角色与文本版权归网易及原作者所有。</p>
        <p class="mono">DATA SNAPSHOT · 2026.11.29 · © {{ year }} NIGHTINGALE ARCHIVE</p>
      </div>
    </div>
    <div class="footer-watermark serif" aria-hidden="true">夜莺档案</div>
  </footer>
</template>

<style scoped>
.site-footer {
  position: relative;
  overflow: hidden;
  margin-top: 80px;
  padding: 72px 0 28px;
  background: var(--night);
  color: #d9ded5;
}

.footer-top {
  display: flex;
  justify-content: space-between;
  gap: 60px;
  padding-bottom: 52px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}

.footer-brand .eyebrow {
  color: rgba(255, 255, 255, 0.45);
}

.footer-brand h2 {
  margin-top: 20px;
  color: #f3f0e7;
  font-size: clamp(26px, 3vw, 40px);
  line-height: 1.35;
  font-weight: 500;
}

.footer-links {
  display: flex;
  gap: 72px;
  padding-top: 6px;
}

.footer-links > div {
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.footer-label {
  margin-bottom: 4px;
  color: rgba(255, 255, 255, 0.38);
  font-family: var(--font-mono);
  font-size: 16px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.footer-links a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: rgba(255, 255, 255, 0.72);
  font-size: 16px;
  transition: color 150ms ease;
}

.footer-links a:hover {
  color: #fff;
}

.footer-bottom {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  padding-top: 22px;
  color: rgba(255, 255, 255, 0.36);
  font-size: 16px;
  line-height: 1.7;
}

.footer-bottom .mono {
  letter-spacing: 0.08em;
  text-align: right;
}

.footer-watermark {
  position: absolute;
  right: -20px;
  bottom: -50px;
  color: rgba(255, 255, 255, 0.035);
  font-size: clamp(100px, 16vw, 230px);
  line-height: 1;
  pointer-events: none;
  user-select: none;
}

@media (max-width: 820px) {
  .footer-top {
    flex-direction: column;
    gap: 36px;
  }

  .footer-links {
    gap: 48px;
  }

  .footer-bottom {
    flex-direction: column;
  }

  .footer-bottom .mono {
    text-align: left;
  }
}
</style>
