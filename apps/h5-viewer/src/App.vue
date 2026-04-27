<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import {
  AuthApi,
  DocumentApi,
  ShareApi,
  type DocumentDetail,
  type ShareLink,
  type UserSummary
} from "@weilian/shared";

type ViewMode = "home" | "authorizing" | "reader";

type ParsedInput = {
  token: string;
  documentId?: string;
  sourceName?: string;
};

type RecentItem = {
  id: string;
  title: string;
  lastViewedAt: string;
  pageLabel: string;
  sourceName: string;
  viewerUrl: string;
};

const viewMode = ref<ViewMode>("home");
const user = ref<UserSummary | null>(null);
const documentDetail = ref<DocumentDetail | null>(null);
const shareLink = ref<ShareLink | null>(null);
const enteredLink = ref("");
const currentPage = ref(1);
const totalPages = ref(18);
const showCatalog = ref(false);
const showShare = ref(false);
const showMore = ref(false);
const authHint = ref("请输入后台生成的链接，系统会模拟身份识别后打开文档。");
const trackingLogs = ref<string[]>(["start: 进入文件查看端"]);
const trackingTimer = ref<number | null>(null);

const directoryItems = [
  "1. 平台定位与解决问题",
  "2. 核心传播流程",
  "3. 用户身份识别",
  "4. 动态水印设计",
  "5. 数据分析与归因",
  "6. 典型应用场景"
];

const recentItems = ref<RecentItem[]>([
  {
    id: "recent-1",
    title: "2026 招生宣传手册",
    lastViewedAt: "今天 15:36",
    pageLabel: "上次看到第 12 / 18 页",
    sourceName: "李四",
    viewerUrl:
      "http://localhost:5174/?share_token=WL-DOC001-ROOT-LISI&doc_id=doc-001&source=李四"
  },
  {
    id: "recent-2",
    title: "重点项目合作方案",
    lastViewedAt: "昨天 10:08",
    pageLabel: "上次看到第 7 / 20 页",
    sourceName: "赵六",
    viewerUrl:
      "http://localhost:5174/?share_token=WL-DOC002-ROOT-ZHAO&doc_id=doc-002&source=赵六"
  }
]);

const watermarkRows = computed(() => {
  const currentUser = user.value;
  if (!currentUser) return [];
  return Array.from({ length: 12 }).map((_, index) => ({
    id: index,
    text: `${currentUser.nickname} ${currentUser.phoneMasked} · 来源 ${shareLink.value?.creatorName ?? "系统分享"}`
  }));
});

const progressPercent = computed(() => Math.round((currentPage.value / totalPages.value) * 100));

const currentViewerUrl = computed(() => {
  if (!shareLink.value || !documentDetail.value) return "";
  const sourceName = encodeURIComponent(shareLink.value.creatorName);
  return `http://localhost:5174/?share_token=${shareLink.value.token}&doc_id=${documentDetail.value.id}&source=${sourceName}`;
});

function parseViewerInput(raw: string): ParsedInput | null {
  const value = raw.trim();
  if (!value) return null;

  if (/^https?:\/\//i.test(value)) {
    try {
      const url = new URL(value);
      const token =
        url.searchParams.get("share_token") ??
        url.searchParams.get("shareToken") ??
        url.searchParams.get("token");
      if (!token) return null;
      return {
        token,
        documentId: url.searchParams.get("doc_id") ?? url.searchParams.get("documentId") ?? undefined,
        sourceName: url.searchParams.get("source") ?? undefined
      };
    } catch {
      return null;
    }
  }

  return { token: value };
}

async function openFromInput(raw: string) {
  const parsed = parseViewerInput(raw);
  if (!parsed) {
    authHint.value = "链接格式未识别，请输入后台生成的完整链接或 share_token。";
    return;
  }

  viewMode.value = "authorizing";
  authHint.value = "正在校验链接并模拟微信身份识别...";
  await AuthApi.getWechatAuthUrl();

  window.setTimeout(async () => {
    user.value = await AuthApi.mockLoginByShareToken(parsed.token);
    const resolvedShare = await ShareApi.getShareDetail(parsed.token);
    shareLink.value = {
      ...resolvedShare,
      creatorName: parsed.sourceName ?? resolvedShare.creatorName
    };

    const docId = parsed.documentId ?? resolvedShare.documentId;
    documentDetail.value = await DocumentApi.getDocumentDetail(docId);
    totalPages.value = docId === "doc-002" ? 20 : 18;
    currentPage.value = 1;
    showCatalog.value = false;
    showShare.value = false;
    showMore.value = false;
    viewMode.value = "reader";
    authHint.value = "已完成身份识别，进入文档阅读页。";
    trackingLogs.value = [`open: ${parsed.token}`, "auth_success", "page_change: 1"];
    startTracking();
    rememberCurrentDocument();
  }, 850);
}

function rememberCurrentDocument() {
  if (!documentDetail.value || !shareLink.value) return;
  const nextItem: RecentItem = {
    id: `recent-${documentDetail.value.id}`,
    title: documentDetail.value.title,
    lastViewedAt: "刚刚",
    pageLabel: `上次看到第 ${currentPage.value} / ${totalPages.value} 页`,
    sourceName: shareLink.value.creatorName,
    viewerUrl: currentViewerUrl.value
  };
  recentItems.value = [
    nextItem,
    ...recentItems.value.filter((item) => item.id !== nextItem.id)
  ].slice(0, 4);
}

function startTracking() {
  stopTracking();
  trackingTimer.value = window.setInterval(() => {
    trackingLogs.value.push(`heartbeat: 第 ${currentPage.value} 页停留中`);
    if (trackingLogs.value.length > 8) trackingLogs.value.shift();
  }, 4800);
}

function stopTracking() {
  if (trackingTimer.value !== null) {
    window.clearInterval(trackingTimer.value);
    trackingTimer.value = null;
  }
}

function turnPage(step: number) {
  const next = Math.min(totalPages.value, Math.max(1, currentPage.value + step));
  if (next === currentPage.value) return;
  currentPage.value = next;
  trackingLogs.value.push(`page_change: ${currentPage.value}`);
  if (trackingLogs.value.length > 8) trackingLogs.value.shift();
  rememberCurrentDocument();
}

async function createChildShare() {
  if (!documentDetail.value || !shareLink.value || !user.value) return;
  const created = await ShareApi.createChildShare(documentDetail.value.id, shareLink.value.id);
  shareLink.value = {
    ...created,
    creatorName: user.value.nickname
  };
  trackingLogs.value.push(`share_token: ${created.token}`);
  if (trackingLogs.value.length > 8) trackingLogs.value.shift();
  rememberCurrentDocument();
}

function goHome() {
  stopTracking();
  viewMode.value = "home";
  showCatalog.value = false;
  showShare.value = false;
  showMore.value = false;
}

onMounted(() => {
  const params = new URLSearchParams(window.location.search);
  const token = params.get("share_token") ?? params.get("shareToken") ?? params.get("token");
  const docId = params.get("doc_id") ?? params.get("documentId") ?? undefined;
  const sourceName = params.get("source") ?? undefined;
  if (token) {
    const input = `http://localhost:5174/?share_token=${token}${docId ? `&doc_id=${docId}` : ""}${
      sourceName ? `&source=${encodeURIComponent(sourceName)}` : ""
    }`;
    enteredLink.value = input;
    void openFromInput(input);
  }
});

onBeforeUnmount(() => {
  stopTracking();
});
</script>

<template>
  <div class="mobile-shell">
    <div class="viewer-shell">
      <template v-if="viewMode === 'home'">
        <header class="home-header">
          <div class="header-copy">
            <span class="brand-pill">微链文档</span>
            <h1>文件查看端</h1>
            <p>输入后台生成的查看链接，或从最近看过的 PDF 继续阅读。</p>
          </div>

          <div class="link-entry">
            <div class="link-input-wrap">
              <span class="link-tag">链接</span>
              <input
                v-model="enteredLink"
                type="text"
                placeholder="粘贴后台生成的完整链接或 share_token"
              />
            </div>
            <button class="primary-btn" @click="openFromInput(enteredLink)">打开文件</button>
          </div>
        </header>

        <main class="home-content">
          <section class="recent-panel">
            <div class="section-head">
              <div>
                <h2>最近看过的 PDF</h2>
                <p>支持从上次阅读位置继续进入文档。</p>
              </div>
              <button class="ghost-btn" @click="enteredLink = recentItems[0]?.viewerUrl ?? ''">填入示例链接</button>
            </div>

            <div class="recent-list">
              <article v-for="item in recentItems" :key="item.id" class="recent-card">
                <div class="recent-cover">PDF</div>
                <div class="recent-body">
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.lastViewedAt }} · {{ item.pageLabel }}</small>
                  <span>来源：{{ item.sourceName }}</span>
                </div>
                <button class="text-btn" @click="openFromInput(item.viewerUrl)">继续查看</button>
              </article>
            </div>
          </section>
        </main>

        <footer class="home-nav">
          <button class="nav-chip active">
            <strong>首页</strong>
            <span>文件入口</span>
          </button>
          <button class="nav-chip">
            <strong>最近</strong>
            <span>后续可扩展</span>
          </button>
          <button class="nav-chip">
            <strong>我的</strong>
            <span>暂未设计</span>
          </button>
        </footer>
      </template>

      <template v-else-if="viewMode === 'authorizing'">
        <div class="auth-screen">
          <div class="auth-card">
            <div class="wechat-mark">微</div>
            <h1>正在打开文件</h1>
            <p>{{ authHint }}</p>
            <div class="loading-row">
              <i />
              <span>已预留真实 OAuth 接口位置</span>
            </div>
          </div>
        </div>
      </template>

      <template v-else>
        <header class="mobile-topbar">
          <button class="icon-btn" @click="goHome">返回</button>
          <div class="title-block">
            <strong>{{ documentDetail?.title }}</strong>
            <small>来源：{{ shareLink?.creatorName }}</small>
          </div>
          <button class="icon-btn" @click="showMore = !showMore">更多</button>
        </header>

        <main class="reader-area">
          <div class="watermark-layer">
            <span v-for="row in watermarkRows" :key="row.id">{{ row.text }}</span>
          </div>

          <section class="paper">
            <div class="paper-head">
              <span>{{ documentDetail?.coverLabel }}</span>
              <strong>{{ documentDetail?.title }}</strong>
              <small>{{ documentDetail?.summary }}</small>
            </div>

            <div class="paper-section">
              <h3>文件预览区</h3>
              <p>
                这里保留“像 PDF 一样的查看区”。后续你如果要换成真实 PDF.js，
                主要替换这一块即可，上方标题、水印、页码和底部交互可以继续沿用。
              </p>
              <ul>
                <li>阅读人：{{ user?.nickname }} {{ user?.phoneMasked }}</li>
                <li>来源用户：{{ shareLink?.creatorName }}</li>
                <li>当前页：第 {{ currentPage }} / {{ totalPages }} 页</li>
              </ul>
            </div>

            <div class="paper-section">
              <h3>传播链路说明</h3>
              <p>
                当前打开的文件由链接中的 `share_token` 识别，后续可以和后台、分析端的传播链路继续对接。
              </p>
            </div>

            <div class="page-turner">
              <button class="ghost-btn" @click="turnPage(-1)">上一页</button>
              <button class="ghost-btn" @click="turnPage(1)">下一页</button>
            </div>
          </section>
        </main>

        <section class="status-strip">
          <span>页码 {{ currentPage }}/{{ totalPages }}</span>
          <div class="progress-bar"><i :style="{ width: `${progressPercent}%` }" /></div>
          <span>{{ progressPercent }}%</span>
        </section>

        <section class="tracking-card">
          <strong>阅读反馈</strong>
          <small v-for="log in trackingLogs" :key="log">{{ log }}</small>
        </section>

        <footer class="bottom-bar">
          <button class="bar-action" @click="showCatalog = !showCatalog">
            <strong>目录</strong>
            <span>章节导航</span>
          </button>
          <button class="bar-action" @click="turnPage(1)">
            <strong>翻页</strong>
            <span>继续阅读</span>
          </button>
          <button class="bar-action primary" @click="showShare = true">
            <strong>分享</strong>
            <span>生成子链接</span>
          </button>
          <button class="bar-action" @click="showMore = !showMore">
            <strong>更多</strong>
            <span>查看地址</span>
          </button>
        </footer>

        <div v-if="showCatalog" class="sheet-mask" @click.self="showCatalog = false">
          <div class="sheet">
            <div class="sheet-head">
              <strong>目录导航</strong>
              <button class="icon-btn" @click="showCatalog = false">关闭</button>
            </div>
            <button
              v-for="(item, index) in directoryItems"
              :key="item"
              class="catalog-item"
              @click="currentPage = index + 1; showCatalog = false; rememberCurrentDocument()"
            >
              <span>{{ item }}</span>
              <small>跳转至第 {{ index + 1 }} 页</small>
            </button>
          </div>
        </div>

        <div v-if="showShare" class="sheet-mask" @click.self="showShare = false">
          <div class="sheet">
            <div class="sheet-head">
              <strong>安全分享</strong>
              <button class="icon-btn" @click="showShare = false">关闭</button>
            </div>
            <div class="share-preview">
              <span>来源：{{ shareLink?.creatorName }}</span>
              <strong>{{ currentViewerUrl }}</strong>
              <small>点击“微信分享”后，会模拟生成新的子级 share_token。</small>
            </div>
            <div class="sheet-actions">
              <button class="ghost-btn" @click="enteredLink = currentViewerUrl">回填到首页</button>
              <button class="primary-btn" @click="createChildShare">微信分享</button>
            </div>
          </div>
        </div>

        <div v-if="showMore" class="sheet-mask" @click.self="showMore = false">
          <div class="sheet">
            <div class="sheet-head">
              <strong>更多信息</strong>
              <button class="icon-btn" @click="showMore = false">关闭</button>
            </div>
            <div class="more-list">
              <article>
                <strong>当前打开链接</strong>
                <small>{{ currentViewerUrl }}</small>
              </article>
              <article>
                <strong>动态水印</strong>
                <small>当前采用半透明平铺模式，不影响阅读区识别。</small>
              </article>
            </div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.mobile-shell {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  padding: 0;
}

.viewer-shell {
  width: min(100%, 430px);
  min-height: 100vh;
  background: linear-gradient(180deg, #f9fbfe, #f2f6fb);
  position: relative;
}

.home-header,
.recent-panel,
.auth-card,
.tracking-card,
.sheet,
.paper {
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid rgba(217, 228, 240, 0.96);
  box-shadow: 0 18px 40px rgba(32, 78, 130, 0.08);
}

.home-header {
  margin: 18px 16px 14px;
  border-radius: 26px;
  padding: 20px;
  display: grid;
  gap: 18px;
}

.brand-pill {
  display: inline-flex;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--wl-primary-soft);
  color: var(--wl-primary);
  margin-bottom: 10px;
}

.header-copy h1,
.auth-card h1 {
  margin: 0 0 10px;
}

.header-copy p,
.section-head p,
.auth-card p,
.paper-head small,
.paper-section p,
.paper-section li,
.share-preview span,
.share-preview small,
.tracking-card small,
.more-list small,
.recent-body small,
.recent-body span,
.title-block small {
  color: var(--wl-text-soft);
  line-height: 1.8;
}

.link-entry {
  display: grid;
  gap: 12px;
}

.link-input-wrap {
  display: grid;
  grid-template-columns: auto 1fr;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 18px;
  border: 1px solid var(--wl-line);
  background: rgba(248, 251, 255, 0.92);
}

.link-tag {
  padding: 7px 10px;
  border-radius: 999px;
  background: var(--wl-primary-soft);
  color: var(--wl-primary);
  font-size: 12px;
}

.link-input-wrap input {
  border: none;
  padding: 0;
  background: transparent;
  outline: none;
}

.home-content {
  padding: 0 16px 120px;
}

.recent-panel {
  border-radius: 24px;
  padding: 18px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: start;
  margin-bottom: 16px;
}

.section-head h2 {
  margin: 0 0 8px;
  font-size: 22px;
}

.recent-list {
  display: grid;
  gap: 14px;
}

.recent-card {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 14px;
  align-items: center;
  padding: 14px;
  border-radius: 18px;
  background: var(--wl-bg-soft);
  border: 1px solid var(--wl-line);
}

.recent-cover {
  width: 58px;
  height: 58px;
  border-radius: 18px;
  display: grid;
  place-items: center;
  color: white;
  font-weight: 700;
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
}

.recent-body strong,
.title-block strong,
.paper-head strong {
  display: block;
}

.home-nav,
.bottom-bar {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  width: min(100%, 430px);
  display: grid;
  gap: 10px;
  padding: 12px 16px calc(12px + env(safe-area-inset-bottom));
  background: rgba(250, 252, 255, 0.96);
  border-top: 1px solid rgba(217, 228, 240, 0.9);
  backdrop-filter: blur(16px);
}

.home-nav {
  bottom: 0;
  grid-template-columns: repeat(3, 1fr);
}

.nav-chip,
.bar-action,
.icon-btn,
.primary-btn,
.ghost-btn,
.catalog-item,
.text-btn {
  border: none;
  background: transparent;
  font: inherit;
}

.nav-chip,
.bar-action {
  border-radius: 18px;
  padding: 12px 8px;
  display: grid;
  justify-items: center;
  gap: 4px;
  background: rgba(233, 241, 251, 0.72);
  color: var(--wl-primary);
}

.nav-chip.active,
.bar-action.primary {
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  color: white;
}

.nav-chip span,
.bar-action span {
  font-size: 12px;
  opacity: 0.84;
}

.auth-screen {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
}

.auth-card {
  width: 100%;
  border-radius: 28px;
  padding: 28px 24px;
  text-align: center;
}

.wechat-mark {
  width: 72px;
  height: 72px;
  border-radius: 24px;
  display: grid;
  place-items: center;
  color: white;
  font-size: 26px;
  font-weight: 700;
  margin: 0 auto 20px;
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
}

.loading-row,
.sheet-actions,
.page-turner {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.loading-row {
  margin-top: 18px;
  color: var(--wl-text-soft);
}

.loading-row i {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(79, 134, 198, 0.3);
  border-top-color: var(--wl-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.mobile-topbar {
  position: sticky;
  top: 0;
  z-index: 8;
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 12px;
  align-items: center;
  padding: calc(18px + env(safe-area-inset-top)) 16px 14px;
  background: rgba(247, 251, 255, 0.92);
  backdrop-filter: blur(18px);
  border-bottom: 1px solid rgba(217, 228, 240, 0.8);
}

.title-block {
  min-width: 0;
}

.title-block strong,
.title-block small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.icon-btn {
  padding: 10px 12px;
  border-radius: 14px;
  background: rgba(233, 241, 251, 0.88);
  color: var(--wl-primary);
}

.reader-area {
  position: relative;
  padding: 18px 16px 8px;
}

.watermark-layer {
  position: absolute;
  inset: 24px 16px 16px;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  align-content: start;
  gap: 36px 18px;
  transform: rotate(-19deg);
  pointer-events: none;
  z-index: 2;
  opacity: 0.16;
}

.watermark-layer span {
  color: var(--wl-text);
  font-size: 12px;
}

.paper {
  position: relative;
  z-index: 1;
  border-radius: 28px;
  min-height: 540px;
  padding: 24px 20px 28px;
}

.paper-head {
  padding-bottom: 18px;
  border-bottom: 1px solid var(--wl-line);
}

.paper-head span {
  display: inline-block;
  padding: 6px 10px;
  border-radius: 999px;
  color: var(--wl-primary);
  background: var(--wl-primary-soft);
  margin-bottom: 14px;
}

.paper-head strong {
  font-size: 24px;
  margin-bottom: 8px;
}

.paper-section {
  padding: 18px 0;
  border-bottom: 1px solid rgba(217, 228, 240, 0.7);
}

.paper-section h3 {
  margin: 0 0 12px;
}

.paper-section ul {
  margin: 0;
  padding-left: 20px;
}

.page-turner {
  padding-top: 22px;
}

.status-strip {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 12px;
  align-items: center;
  padding: 0 16px;
  color: var(--wl-text-soft);
}

.progress-bar {
  height: 10px;
  border-radius: 999px;
  background: rgba(217, 228, 240, 0.9);
  overflow: hidden;
}

.progress-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--wl-primary), var(--wl-accent));
}

.tracking-card {
  margin: 14px 16px 120px;
  border-radius: 22px;
  padding: 16px 18px;
  display: grid;
  gap: 6px;
}

.bottom-bar {
  bottom: 0;
  grid-template-columns: repeat(4, 1fr);
}

.sheet-mask {
  position: fixed;
  inset: 0;
  background: rgba(15, 36, 61, 0.28);
  display: flex;
  align-items: end;
  justify-content: center;
  padding: 20px 12px;
}

.sheet {
  width: min(100%, 430px);
  border-radius: 28px 28px 20px 20px;
  padding: 20px 18px calc(18px + env(safe-area-inset-bottom));
  display: grid;
  gap: 14px;
}

.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.catalog-item {
  text-align: left;
  padding: 14px;
  border-radius: 16px;
  background: var(--wl-bg-soft);
}

.catalog-item span,
.catalog-item small {
  display: block;
}

.share-preview,
.more-list {
  display: grid;
  gap: 12px;
}

.share-preview {
  padding: 16px;
  border-radius: 18px;
  background: var(--wl-bg-soft);
}

.share-preview strong,
.more-list strong {
  word-break: break-all;
}

.more-list article {
  padding: 14px 16px;
  border-radius: 16px;
  background: var(--wl-bg-soft);
}

.primary-btn,
.ghost-btn {
  padding: 12px 16px;
  border-radius: 14px;
}

.primary-btn {
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  color: white;
  box-shadow: 0 12px 22px rgba(40, 94, 168, 0.18);
}

.ghost-btn {
  background: rgba(233, 241, 251, 0.85);
  color: var(--wl-primary);
}

.text-btn {
  color: var(--wl-primary);
  padding: 0;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
