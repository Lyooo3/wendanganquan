<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import {
  AnalyticsApi,
  AuthApi,
  DocumentApi,
  ShareApi,
  type DocumentDetail,
  type DocumentSummary,
  type MetricCard,
  type ShareLink,
  type ShareVisitRecord,
  type TrendPoint,
  type UserSummary
} from "@weilian/shared";

type ViewKey = "dashboard" | "documents" | "upload" | "shares" | "permissions";
const CATEGORY_STORAGE_KEY = "weilian-admin-categories";
const DEFAULT_CATEGORIES = ["招生资料", "商务方案", "内部材料"];

const loggedIn = ref(false);
const loading = ref(false);
const uploadingDocument = ref(false);
const currentUser = ref<UserSummary | null>(null);
const currentView = ref<ViewKey>("dashboard");
const documents = ref<DocumentSummary[]>([]);
const selectedDocId = ref("");
const selectedDocument = ref<DocumentDetail | null>(null);
const metrics = ref<MetricCard[]>([]);
const trends = ref<TrendPoint[]>([]);
const shareLinks = ref<ShareLink[]>([]);
const visitRecords = ref<ShareVisitRecord[]>([]);
const activeShare = ref<ShareLink | null>(null);
const shareDialogOpen = ref(false);
const creatingLink = ref(false);
const flashMessage = ref("");
const errorMessage = ref("");
const selectedFile = ref<File | null>(null);
const selectedCoverFile = ref<File | null>(null);
const dragOver = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);
const coverInput = ref<HTMLInputElement | null>(null);
const categoryDraft = ref("");
const categories = ref<string[]>([...DEFAULT_CATEGORIES]);
const categoryDropdownOpen = ref(false);

const account = ref("admin");
const password = ref("");

const uploadForm = reactive({
  title: "",
  category: DEFAULT_CATEGORIES[0],
  summary: "",
  watermarkEnabled: true,
  coverLabel: ""
});

const shareForm = reactive({
  expiryLabel: "7天有效",
  visitLimitLabel: "不限次数"
});

const permissions = reactive({
  wechatRequired: true,
  allowForward: true,
  timeLimit: true,
  visitLimit: false
});

const filters = reactive({
  keyword: "",
  status: "全部"
});

const navItems: Array<{ key: ViewKey; label: string; hint: string }> = [
  { key: "dashboard", label: "首页概览", hint: "总览" },
  { key: "documents", label: "文档管理", hint: "列表" },
  { key: "upload", label: "文档上传", hint: "新建" },
  { key: "shares", label: "分享链接", hint: "链路" },
  { key: "permissions", label: "权限设置", hint: "规则" }
];

const filteredDocuments = computed(() =>
  documents.value.filter((item) => {
    const keywordOk = !filters.keyword || item.title.includes(filters.keyword);
    const statusOk = filters.status === "全部" || item.status === filters.status;
    return keywordOk && statusOk;
  })
);

const dashboardRanking = computed(() => [...documents.value].sort((a, b) => b.visits - a.visits).slice(0, 4));
const recentDocuments = computed(() =>
  [...documents.value].sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1)).slice(0, 5)
);
const trendMax = computed(() => Math.max(...trends.value.map((item) => item.visits), 1));
const selectedFileName = computed(() => selectedFile.value?.name ?? "未选择文件");
const selectedFileSize = computed(() => formatFileSize(selectedFile.value?.size ?? 0));
const selectedCoverName = computed(() => selectedCoverFile.value?.name ?? "未选择封面");
const coverPreviewUrl = computed(() => (selectedCoverFile.value ? URL.createObjectURL(selectedCoverFile.value) : ""));

function setError(error: unknown) {
  errorMessage.value = error instanceof Error ? error.message : "操作失败，请稍后重试";
}

function clearMessages() {
  errorMessage.value = "";
}

function persistCategories() {
  localStorage.setItem(CATEGORY_STORAGE_KEY, JSON.stringify(categories.value));
}

function loadCategories() {
  const raw = localStorage.getItem(CATEGORY_STORAGE_KEY);
  if (!raw) return;
  try {
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed) && parsed.every((item) => typeof item === "string")) {
      const sanitized = parsed.map((item) => item.trim()).filter(Boolean);
      categories.value = sanitized.length ? sanitized : [...DEFAULT_CATEGORIES];
      if (!categories.value.includes(uploadForm.category)) {
        uploadForm.category = categories.value[0];
      }
    }
  } catch {
    categories.value = [...DEFAULT_CATEGORIES];
  }
}

function formatFileSize(size: number) {
  if (size <= 0) return "0 KB";
  if (size < 1024 * 1024) return `${Math.max(1, Math.round(size / 1024))} KB`;
  return `${(size / (1024 * 1024)).toFixed(2)} MB`;
}

function pickFile() {
  fileInput.value?.click();
}

function pickCoverFile() {
  coverInput.value?.click();
}

function applySelectedFile(file: File | null) {
  if (!file) return;
  if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
    setError(new Error("当前只支持上传 PDF 文件"));
    return;
  }
  clearMessages();
  selectedFile.value = file;
  if (!uploadForm.title.trim()) {
    uploadForm.title = file.name.replace(/\.pdf$/i, "");
  }
}

function handleFileChange(event: Event) {
  const target = event.target as HTMLInputElement;
  applySelectedFile(target.files?.[0] ?? null);
}

function applySelectedCover(file: File | null) {
  if (!file) return;
  if (!file.type.startsWith("image/")) {
    setError(new Error("封面仅支持图片文件"));
    return;
  }
  clearMessages();
  selectedCoverFile.value = file;
}

function handleCoverChange(event: Event) {
  const target = event.target as HTMLInputElement;
  applySelectedCover(target.files?.[0] ?? null);
}

function handleDrop(event: DragEvent) {
  event.preventDefault();
  dragOver.value = false;
  applySelectedFile(event.dataTransfer?.files?.[0] ?? null);
}

function removeSelectedFile() {
  selectedFile.value = null;
  if (fileInput.value) {
    fileInput.value.value = "";
  }
}

function removeSelectedCover() {
  selectedCoverFile.value = null;
  if (coverInput.value) {
    coverInput.value.value = "";
  }
}

function addCategory() {
  const next = categoryDraft.value.trim();
  if (!next) return;
  if (categories.value.includes(next)) {
    categoryDraft.value = "";
    uploadForm.category = next;
    return;
  }
  categories.value = [...categories.value, next];
  uploadForm.category = next;
  categoryDraft.value = "";
  persistCategories();
}

function removeCategory(category: string) {
  if (categories.value.length === 1) return;
  categories.value = categories.value.filter((item) => item !== category);
  if (!categories.value.includes(uploadForm.category)) {
    uploadForm.category = categories.value[0] ?? DEFAULT_CATEGORIES[0];
  }
  persistCategories();
}

async function loadDocuments() {
  documents.value = await DocumentApi.listDocuments();
  if (!selectedDocId.value && documents.value.length) {
    selectedDocId.value = documents.value[0].id;
  }
}

async function loadDashboard() {
  metrics.value = await AnalyticsApi.getOverviewMetrics({
    dateRange: "7天",
    documentId: selectedDocId.value || undefined
  });
  trends.value = await AnalyticsApi.getTrendSeries({
    dateRange: "7天",
    documentId: selectedDocId.value || undefined
  });
}

async function loadDocumentContext(documentId: string) {
  selectedDocId.value = documentId;
  selectedDocument.value = await DocumentApi.getDocumentDetail(documentId);
  shareLinks.value = await ShareApi.listDocumentShares(documentId);
  activeShare.value = shareLinks.value[0] ?? null;
  visitRecords.value = activeShare.value ? await ShareApi.listShareVisits(activeShare.value.id) : [];
}

async function bootstrap() {
  loading.value = true;
  clearMessages();
  try {
    await loadDocuments();
    if (selectedDocId.value) {
      await Promise.all([loadDashboard(), loadDocumentContext(selectedDocId.value)]);
    } else {
      await loadDashboard();
    }
  } catch (error) {
    setError(error);
  } finally {
    loading.value = false;
  }
}

async function submitLogin() {
  if (!account.value.trim()) return;
  loading.value = true;
  clearMessages();
  try {
    currentUser.value = await AuthApi.getCurrentUser();
    loggedIn.value = true;
    await bootstrap();
  } catch (error) {
    setError(error);
  } finally {
    loading.value = false;
  }
}

function handleLogout() {
  loggedIn.value = false;
  loading.value = false;
  uploadingDocument.value = false;
  creatingLink.value = false;
  currentView.value = "dashboard";
  currentUser.value = null;
  documents.value = [];
  selectedDocId.value = "";
  selectedDocument.value = null;
  metrics.value = [];
  trends.value = [];
  shareLinks.value = [];
  visitRecords.value = [];
  activeShare.value = null;
  shareDialogOpen.value = false;
  flashMessage.value = "";
  errorMessage.value = "";
  removeSelectedFile();
  removeSelectedCover();
  password.value = "";
}

async function handleCreateDocument() {
  clearMessages();
  if (!selectedFile.value) {
    setError(new Error("请先选择一个 PDF 文件"));
    return;
  }

  uploadingDocument.value = true;
  try {
    const created = await DocumentApi.uploadDocument(selectedFile.value, {
      title: uploadForm.title || selectedFile.value.name.replace(/\.pdf$/i, ""),
      category: uploadForm.category,
      summary: uploadForm.summary,
      watermarkEnabled: uploadForm.watermarkEnabled,
      coverLabel: uploadForm.coverLabel,
      tags: [uploadForm.category, "后台上传"],
      requireWechatLogin: true,
      allowForward: true
    }, selectedCoverFile.value);
    flashMessage.value = `文档《${created.title}》上传成功。`;
    uploadForm.title = "";
    uploadForm.summary = "";
    uploadForm.coverLabel = "";
    removeSelectedFile();
    removeSelectedCover();
    currentView.value = "documents";
    await bootstrap();
    await loadDocumentContext(created.id);
  } catch (error) {
    setError(error);
  } finally {
    uploadingDocument.value = false;
  }
}

async function handleSelectDocument(documentId: string) {
  clearMessages();
  try {
    await loadDocumentContext(documentId);
    if (currentView.value !== "shares") {
      currentView.value = "documents";
    }
  } catch (error) {
    setError(error);
  }
}

function openShareDialog(documentId: string) {
  selectedDocId.value = documentId;
  shareDialogOpen.value = true;
}

async function createRootLink() {
  creatingLink.value = true;
  clearMessages();
  try {
    const link = await ShareApi.createRootShare(selectedDocId.value, {
      expiryLabel: shareForm.expiryLabel,
      visitLimitLabel: shareForm.visitLimitLabel
    });
    shareLinks.value = [link, ...shareLinks.value];
    activeShare.value = link;
    visitRecords.value = [];
    shareDialogOpen.value = false;
    currentView.value = "shares";
    flashMessage.value = `已为《${selectedDocument.value?.title ?? "当前文档"}》生成分享链接。`;
    await loadDocuments();
    await loadDashboard();
  } catch (error) {
    setError(error);
  } finally {
    creatingLink.value = false;
  }
}

async function handlePickShare(share: ShareLink) {
  clearMessages();
  try {
    activeShare.value = share;
    visitRecords.value = await ShareApi.listShareVisits(share.id);
  } catch (error) {
    setError(error);
  }
}

function metricTone(label: string) {
  if (label.includes("分享")) return "accent";
  if (label.includes("转化")) return "success";
  return "default";
}

watch(flashMessage, (value) => {
  if (!value) return;
  window.setTimeout(() => {
    if (flashMessage.value === value) {
      flashMessage.value = "";
    }
  }, 2600);
});

onMounted(() => {
  loadCategories();
  void AuthApi.getCurrentUser()
    .then((user) => {
      currentUser.value = user;
    })
    .catch(() => undefined);
});
</script>

<template>
  <div v-if="!loggedIn" class="login-screen">
    <div class="login-panel">
      <div class="login-brand">
        <span class="brand-pill">微链文档</span>
        <h1>受控文档分发管理后台</h1>
        <p>当前后台已接入本地 FastAPI 服务，可直接读取 MySQL 里的文档、分享链路和分析数据。</p>
      </div>
      <div class="login-card">
        <label>
          登录账号
          <input v-model="account" type="text" placeholder="请输入管理员账号" />
        </label>
        <label>
          登录密码
          <input v-model="password" type="password" placeholder="原型阶段可任意输入" />
        </label>
        <button class="primary-btn block" :disabled="loading" @click="submitLogin">
          {{ loading ? "登录中..." : "进入后台" }}
        </button>
        <p v-if="errorMessage" class="error-text">{{ errorMessage }}</p>
      </div>
    </div>
  </div>

  <div v-else class="admin-shell">
    <aside class="sidebar">
      <div>
        <div class="brand-card">
          <div class="brand-logo">微</div>
          <div>
            <strong>微链文档</strong>
            <span>传播管理平台</span>
          </div>
        </div>
        <nav class="nav-list">
          <button
            v-for="item in navItems"
            :key="item.key"
            :class="['nav-item', { active: currentView === item.key }]"
            @click="currentView = item.key"
          >
            <span>{{ item.label }}</span>
            <small>{{ item.hint }}</small>
          </button>
        </nav>
      </div>
      <div class="sidebar-footer">
        <span>当前账号</span>
        <strong>{{ currentUser?.nickname ?? "系统管理员" }}</strong>
        <button class="ghost-btn logout-btn" type="button" @click="handleLogout">退出登录</button>
      </div>
    </aside>

    <main class="content">
      <header class="topbar">
        <div>
          <h2>{{ navItems.find((item) => item.key === currentView)?.label }}</h2>
          <p>已切换为真实后端数据源，支持文档管理、分享链接和分析数据联动。</p>
        </div>
        <div class="topbar-actions">
          <input class="search-input" placeholder="搜索文档、分享链接、责任人" />
          <button class="ghost-btn">后端已连接</button>
          <div class="avatar">{{ currentUser?.nickname?.slice(0, 1) ?? "管" }}</div>
        </div>
      </header>

      <transition name="fade">
        <div v-if="flashMessage" class="flash">{{ flashMessage }}</div>
      </transition>
      <div v-if="errorMessage" class="error-box">{{ errorMessage }}</div>

      <section v-if="currentView === 'dashboard'" class="page-grid">
        <div class="metrics-grid">
          <article
            v-for="metric in metrics"
            :key="metric.id"
            :class="['metric-card', metricTone(metric.label)]"
          >
            <span>{{ metric.label }}</span>
            <strong>{{ metric.value }}</strong>
            <small>{{ metric.trend }}</small>
          </article>
        </div>

        <div class="panel chart-panel">
          <div class="panel-head">
            <div>
              <h3>访问趋势</h3>
              <p>近 7 天文档访问和分享趋势</p>
            </div>
          </div>
          <div class="line-chart">
            <div class="line-track">
              <div v-for="point in trends" :key="point.label" class="line-column">
                <div class="line-column-bars">
                  <div class="bar visits" :style="{ height: `${(point.visits / trendMax) * 100}%` }" />
                  <div class="bar shares" :style="{ height: `${(point.shares / trendMax) * 100}%` }" />
                </div>
                <small>{{ point.label }}</small>
              </div>
            </div>
          </div>
        </div>

        <div class="panel rank-panel">
          <div class="panel-head">
            <div>
              <h3>文档排行榜</h3>
              <p>按访问热度排序</p>
            </div>
          </div>
          <div class="rank-list">
            <article v-for="(doc, index) in dashboardRanking" :key="doc.id" class="rank-item">
              <span class="rank-num">0{{ index + 1 }}</span>
              <div>
                <strong>{{ doc.title }}</strong>
                <small>{{ doc.category }} · {{ doc.shares }} 次分享</small>
              </div>
              <em>{{ doc.visits }}</em>
            </article>
          </div>
        </div>

        <div class="panel table-panel">
          <div class="panel-head">
            <div>
              <h3>最近文档</h3>
              <p>最近创建或更新的资料</p>
            </div>
            <button class="primary-btn" @click="currentView = 'upload'">上传新文档</button>
          </div>
          <table>
            <thead>
              <tr>
                <th>文档名称</th>
                <th>创建时间</th>
                <th>访问量</th>
                <th>分享次数</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="doc in recentDocuments" :key="doc.id">
                <td>{{ doc.title }}</td>
                <td>{{ doc.createdAt }}</td>
                <td>{{ doc.visits }}</td>
                <td>{{ doc.shares }}</td>
                <td>
                  <button class="text-btn" @click="handleSelectDocument(doc.id)">查看详情</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-else-if="currentView === 'documents'" class="page-grid documents-page">
        <div class="panel table-panel">
          <div class="panel-head">
            <div>
              <h3>文档列表</h3>
              <p>支持真实读取文档列表与详情</p>
            </div>
            <div class="toolbar">
              <input v-model="filters.keyword" class="search-input small" placeholder="搜索文档标题" />
              <select v-model="filters.status">
                <option>全部</option>
                <option>已发布</option>
                <option>草稿</option>
                <option>已下线</option>
              </select>
            </div>
          </div>
          <table>
            <thead>
              <tr>
                <th>文档名称</th>
                <th>分类</th>
                <th>状态</th>
                <th>访问量</th>
                <th>分享次数</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="doc in filteredDocuments" :key="doc.id" :class="{ highlighted: doc.id === selectedDocId }">
                <td>
                  <strong>{{ doc.title }}</strong>
                  <small>{{ doc.createdAt }}</small>
                </td>
                <td>{{ doc.category }}</td>
                <td><span class="status-tag">{{ doc.status }}</span></td>
                <td>{{ doc.visits }}</td>
                <td>{{ doc.shares }}</td>
                <td class="actions">
                  <button class="text-btn" @click="handleSelectDocument(doc.id)">详情</button>
                  <button class="text-btn" @click="openShareDialog(doc.id)">生成链接</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="panel detail-panel" v-if="selectedDocument">
          <div class="panel-head">
            <div>
              <h3>{{ selectedDocument.title }}</h3>
              <p>{{ selectedDocument.summary || "暂无简介" }}</p>
            </div>
            <button class="ghost-btn" @click="openShareDialog(selectedDocument.id)">生成 root_token</button>
          </div>
          <div class="detail-grid">
            <article>
              <span>责任部门</span>
              <strong>{{ selectedDocument.owner || "未设置" }}</strong>
            </article>
            <article>
              <span>阅读完成率</span>
              <strong>{{ selectedDocument.progressRate }}%</strong>
            </article>
            <article>
              <span>水印状态</span>
              <strong>{{ selectedDocument.watermarkEnabled ? "已启用" : "未启用" }}</strong>
            </article>
          </div>
          <div class="detail-tags">
            <span v-for="tag in selectedDocument.tags" :key="tag">{{ tag }}</span>
          </div>
          <div class="mini-table">
            <div v-for="record in visitRecords" :key="record.id" class="mini-row">
              <strong>{{ record.viewerName }}</strong>
              <span>来源：{{ record.sourceName }}</span>
              <span>阅读 {{ record.durationMinutes }} 分钟</span>
            </div>
          </div>
        </div>
      </section>

      <section v-else-if="currentView === 'upload'" class="page-grid upload-page">
        <div class="panel upload-panel wide">
          <div class="panel-head">
            <div>
              <h3>文档上传</h3>
              <p>现在可以直接选择 PDF 并上传到本地后端存储，同时自动创建文档记录。</p>
            </div>
          </div>
          <div class="upload-grid">
            <div
              :class="['dropzone', { active: dragOver, filled: !!selectedFile }]"
              @click="pickFile"
              @dragover.prevent="dragOver = true"
              @dragleave.prevent="dragOver = false"
              @drop="handleDrop"
            >
              <input
                ref="fileInput"
                class="hidden-input"
                type="file"
                accept="application/pdf,.pdf"
                @change="handleFileChange"
              />
              <div class="dropzone-icon">PDF</div>
              <template v-if="selectedFile">
                <strong>{{ selectedFileName }}</strong>
                <span>文件大小：{{ selectedFileSize }}</span>
                <div class="dropzone-actions">
                  <button class="ghost-btn small-btn" type="button" @click.stop="pickFile">重新选择</button>
                  <button class="ghost-btn small-btn danger" type="button" @click.stop="removeSelectedFile">移除</button>
                </div>
              </template>
              <template v-else>
                <strong>点击或拖拽 PDF 到这里</strong>
                <span>支持本地 PDF 文件，上传后会自动写入文档记录。</span>
              </template>
            </div>
            <div class="form-grid">
              <label>
                文档标题
                <input v-model="uploadForm.title" placeholder="例如：2026 招生宣传手册" />
              </label>
              <label>
                文档分类
                <select v-model="uploadForm.category">
                  <option v-for="category in categories" :key="category">{{ category }}</option>
                </select>
              </label>
              <div class="category-manager full">
                <button
                  class="category-dropdown-trigger"
                  type="button"
                  @click="categoryDropdownOpen = !categoryDropdownOpen"
                >
                  <span>分类管理</span>
                  <strong>{{ categoryDropdownOpen ? "收起" : "展开" }}</strong>
                </button>
                <div v-if="categoryDropdownOpen" class="category-dropdown-panel">
                  <div class="category-inline">
                    <input v-model="categoryDraft" placeholder="输入自定义分类，例如：产品资料" @keydown.enter.prevent="addCategory" />
                    <button class="ghost-btn small-btn" type="button" @click="addCategory">添加分类</button>
                  </div>
                  <div class="category-tags">
                    <span v-for="category in categories" :key="category" class="category-tag">
                      {{ category }}
                      <button type="button" @click="removeCategory(category)">×</button>
                    </span>
                  </div>
                </div>
              </div>
              <label class="full">
                简介说明
                <textarea v-model="uploadForm.summary" rows="5" placeholder="填写文档用途、传播对象和阅读说明" />
              </label>
              <div class="cover-uploader full">
                <span class="cover-title">封面图片</span>
                <div class="cover-panel">
                  <input
                    ref="coverInput"
                    class="hidden-input"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    @change="handleCoverChange"
                  />
                  <div class="cover-preview" @click="pickCoverFile">
                    <img v-if="coverPreviewUrl" :src="coverPreviewUrl" alt="cover preview" />
                    <span v-else>点击上传封面图</span>
                  </div>
                  <div class="cover-meta">
                    <strong>{{ selectedCoverName }}</strong>
                    <span>支持 PNG、JPG、WEBP，建议竖版封面图。</span>
                    <div class="dropzone-actions">
                      <button class="ghost-btn small-btn" type="button" @click="pickCoverFile">选择图片</button>
                      <button v-if="selectedCoverFile" class="ghost-btn small-btn danger" type="button" @click="removeSelectedCover">移除封面</button>
                    </div>
                  </div>
                </div>
              </div>
              <label class="toggle-field">
                <span>启用动态水印</span>
                <button
                  type="button"
                  :class="['switch', { on: uploadForm.watermarkEnabled }]"
                  @click="uploadForm.watermarkEnabled = !uploadForm.watermarkEnabled"
                >
                  <i />
                </button>
              </label>
            </div>
          </div>
          <div class="form-actions">
            <button class="primary-btn" :disabled="uploadingDocument" @click="handleCreateDocument">
              {{ uploadingDocument ? "上传中..." : "创建文档" }}
            </button>
          </div>
        </div>
      </section>

      <section v-else-if="currentView === 'shares'" class="page-grid">
        <div class="panel table-panel">
          <div class="panel-head">
            <div>
              <h3>分享链接管理</h3>
              <p>按文档真实读取分享链接和访问记录</p>
            </div>
            <button class="primary-btn" @click="openShareDialog(selectedDocId)">生成新链接</button>
          </div>
          <div class="share-card-list">
            <article v-for="link in shareLinks" :key="link.id" class="share-card" @click="handlePickShare(link)">
              <strong>{{ link.token }}</strong>
              <span>{{ link.creatorName }} · {{ link.createdAt }}</span>
              <div class="share-meta">
                <small>{{ link.expiryLabel }}</small>
                <small>{{ link.visitLimitLabel }}</small>
              </div>
            </article>
            <article v-if="shareLinks.length === 0" class="empty-card">
              当前文档还没有分享链接，请先生成 root_token。
            </article>
          </div>
        </div>

        <div class="panel detail-panel">
          <div class="panel-head">
            <div>
              <h3>链接访问情况</h3>
              <p v-if="activeShare">{{ activeShare.token }}</p>
            </div>
          </div>
          <div v-if="activeShare" class="viewer-link-box">
            <span>H5 查看地址</span>
            <strong>{{ activeShare.viewerUrl }}</strong>
          </div>
          <div class="detail-grid" v-if="activeShare">
            <article>
              <span>累计访问</span>
              <strong>{{ activeShare.visits }}</strong>
            </article>
            <article>
              <span>转化人数</span>
              <strong>{{ activeShare.conversions }}</strong>
            </article>
            <article>
              <span>传播路径</span>
              <strong>{{ activeShare.parentShareId ? "子级链接" : "根链接" }}</strong>
            </article>
          </div>
          <div class="mini-table">
            <div v-for="record in visitRecords" :key="record.id" class="mini-row">
              <strong>{{ record.viewerName }}</strong>
              <span>{{ record.openedAt }}</span>
              <span>阅读至第 {{ record.lastPage }} 页</span>
            </div>
          </div>
        </div>
      </section>

      <section v-else class="page-grid">
        <div class="panel permissions-panel wide">
          <div class="panel-head">
            <div>
              <h3>权限控制</h3>
              <p>当前仍为界面展示，后续再补真实校验逻辑。</p>
            </div>
          </div>
          <div class="permission-list">
            <article class="permission-item">
              <div>
                <strong>必须微信登录</strong>
                <p>用户访问链接前需要经过微信身份识别</p>
              </div>
              <button type="button" :class="['switch', { on: permissions.wechatRequired }]" @click="permissions.wechatRequired = !permissions.wechatRequired"><i /></button>
            </article>
            <article class="permission-item">
              <div>
                <strong>允许二次转发</strong>
                <p>关闭后仅允许原始分享链接访问</p>
              </div>
              <button type="button" :class="['switch', { on: permissions.allowForward }]" @click="permissions.allowForward = !permissions.allowForward"><i /></button>
            </article>
            <article class="permission-item">
              <div>
                <strong>限制访问时间</strong>
                <p>设置可访问的有效期和过期提醒</p>
              </div>
              <button type="button" :class="['switch', { on: permissions.timeLimit }]" @click="permissions.timeLimit = !permissions.timeLimit"><i /></button>
            </article>
            <article class="permission-item">
              <div>
                <strong>限制访问次数</strong>
                <p>支持配置访问上限与超限提示</p>
              </div>
              <button type="button" :class="['switch', { on: permissions.visitLimit }]" @click="permissions.visitLimit = !permissions.visitLimit"><i /></button>
            </article>
          </div>
        </div>
      </section>
    </main>

    <div v-if="shareDialogOpen" class="modal-mask" @click.self="shareDialogOpen = false">
      <div class="modal">
        <div class="panel-head">
          <div>
            <h3>生成分享链接</h3>
            <p>{{ selectedDocument?.title ?? "当前文档" }}</p>
          </div>
          <button class="ghost-btn" @click="shareDialogOpen = false">关闭</button>
        </div>
        <label>
          链接有效期
          <select v-model="shareForm.expiryLabel">
            <option>24小时有效</option>
            <option>72小时有效</option>
            <option>7天有效</option>
          </select>
        </label>
        <label>
          访问次数限制
          <select v-model="shareForm.visitLimitLabel">
            <option>不限次数</option>
            <option>最多100次</option>
            <option>最多50次</option>
          </select>
        </label>
        <div class="form-actions">
          <button class="ghost-btn" @click="shareDialogOpen = false">取消</button>
          <button class="primary-btn" :disabled="creatingLink" @click="createRootLink">
            {{ creatingLink ? "生成中..." : "生成 root_token" }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-screen {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 32px;
}

.login-panel {
  width: min(1080px, 100%);
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 28px;
}

.login-brand,
.login-card,
.panel,
.brand-card {
  background: var(--wl-surface);
  border: 1px solid rgba(217, 228, 240, 0.9);
  box-shadow: var(--wl-shadow);
  border-radius: var(--wl-radius-lg);
}

.login-brand {
  padding: 40px;
  background:
    linear-gradient(135deg, rgba(40, 94, 168, 0.94), rgba(79, 134, 198, 0.88)),
    var(--wl-surface);
  color: #f6fbff;
  display: flex;
  flex-direction: column;
  justify-content: end;
  min-height: 460px;
}

.brand-pill {
  align-self: flex-start;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.16);
  margin-bottom: 18px;
}

.login-brand h1 {
  margin: 0 0 16px;
  font-size: 34px;
}

.login-brand p {
  max-width: 440px;
  line-height: 1.8;
  color: rgba(246, 251, 255, 0.86);
}

.login-card {
  padding: 28px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 18px;
}

.login-card label,
.modal label,
.form-grid label {
  display: grid;
  gap: 10px;
  color: var(--wl-text-soft);
  font-size: 14px;
}

input,
textarea,
select {
  width: 100%;
  border: 1px solid var(--wl-line);
  border-radius: 14px;
  padding: 13px 14px;
  outline: none;
  background: rgba(255, 255, 255, 0.98);
  transition: 0.2s ease;
}

input:focus,
textarea:focus,
select:focus {
  border-color: var(--wl-accent);
  box-shadow: 0 0 0 4px rgba(79, 134, 198, 0.14);
}

.admin-shell {
  height: 100vh;
  display: grid;
  grid-template-columns: 280px 1fr;
}

.sidebar {
  margin: 18px;
  margin-right: 0;
  padding: 22px;
  border-radius: 28px;
  background: linear-gradient(180deg, #234f90 0%, #183c69 100%);
  color: #edf5ff;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.brand-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.1);
  box-shadow: none;
  border-color: rgba(255, 255, 255, 0.08);
}

.brand-card strong,
.sidebar-footer strong {
  display: block;
}

.brand-card span,
.sidebar-footer span,
.nav-item small {
  color: rgba(237, 245, 255, 0.72);
}

.brand-logo,
.avatar {
  width: 42px;
  height: 42px;
  border-radius: 16px;
  display: grid;
  place-items: center;
  font-weight: 700;
}

.brand-logo {
  background: rgba(255, 255, 255, 0.18);
}

.nav-list {
  margin-top: 26px;
  display: grid;
  gap: 10px;
}

.nav-item {
  border: none;
  background: transparent;
  color: inherit;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 14px;
  border-radius: 16px;
  cursor: pointer;
}

.nav-item.active,
.nav-item:hover {
  background: rgba(255, 255, 255, 0.14);
}

.sidebar-footer {
  padding-top: 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}

.logout-btn {
  width: 100%;
  margin-top: 14px;
  background: rgba(255, 255, 255, 0.12);
  color: #edf5ff;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.18);
}

.content {
  padding: 18px;
  overflow: auto;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}

.topbar h2 {
  margin: 0 0 8px;
  font-size: 30px;
}

.topbar p,
.panel-head p,
.metric-card span,
.mini-row span,
.share-card span,
.dropzone span {
  color: var(--wl-text-soft);
}

.topbar-actions,
.toolbar,
.form-actions,
.dropzone-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-input {
  min-width: 300px;
}

.search-input.small {
  min-width: 220px;
}

.avatar {
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  color: white;
}

.page-grid {
  display: grid;
  grid-template-columns: 1.5fr 1fr;
  gap: 18px;
}

.metrics-grid {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.metric-card {
  padding: 20px;
  border-radius: var(--wl-radius-md);
  background: var(--wl-surface);
  border: 1px solid var(--wl-line);
  box-shadow: var(--wl-shadow);
}

.metric-card strong {
  display: block;
  margin: 12px 0 8px;
  font-size: 32px;
}

.metric-card.accent {
  background: linear-gradient(180deg, #f7fbff, #eff5fc);
}

.metric-card.success {
  background: linear-gradient(180deg, #f8fcfa, #eef7f2);
}

.panel {
  padding: 22px;
}

.wide {
  grid-column: 1 / -1;
}

.panel-head {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}

.panel-head h3 {
  margin: 0 0 8px;
  font-size: 22px;
}

.line-chart {
  background: linear-gradient(180deg, rgba(233, 241, 251, 0.7), rgba(255, 255, 255, 0.8));
  border-radius: 20px;
  padding: 24px 20px 18px;
  min-height: 300px;
}

.line-track {
  height: 240px;
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 18px;
  align-items: end;
}

.line-column {
  display: grid;
  justify-items: center;
  gap: 12px;
}

.line-column-bars {
  width: 100%;
  display: flex;
  align-items: end;
  justify-content: center;
  gap: 8px;
  height: 220px;
}

.bar {
  width: 24px;
  border-radius: 999px 999px 6px 6px;
  min-height: 16px;
}

.bar.visits {
  background: linear-gradient(180deg, var(--wl-primary), #7cb1e2);
}

.bar.shares {
  background: linear-gradient(180deg, #95badb, #d7e7f6);
}

.rank-list,
.share-card-list,
.permission-list {
  display: grid;
  gap: 14px;
}

.rank-item,
.share-card,
.permission-item {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 14px;
  align-items: center;
  padding: 14px 16px;
  border-radius: 16px;
  background: var(--wl-bg-soft);
  border: 1px solid var(--wl-line);
}

.share-card {
  grid-template-columns: 1fr;
  cursor: pointer;
}

.viewer-link-box {
  margin-bottom: 18px;
  padding: 14px 16px;
  border-radius: 16px;
  background: rgba(233, 241, 251, 0.58);
  border: 1px solid var(--wl-line);
}

.viewer-link-box span {
  display: block;
  margin-bottom: 8px;
  color: var(--wl-text-soft);
}

.viewer-link-box strong {
  display: block;
  word-break: break-all;
  color: var(--wl-primary-strong);
}

.rank-num {
  color: var(--wl-primary);
  font-size: 22px;
  font-weight: 700;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  text-align: left;
  padding: 16px 10px;
  border-bottom: 1px solid rgba(217, 228, 240, 0.9);
  vertical-align: top;
}

tbody tr.highlighted {
  background: rgba(233, 241, 251, 0.65);
}

td strong {
  display: block;
  margin-bottom: 4px;
}

.status-tag {
  display: inline-flex;
  padding: 6px 10px;
  border-radius: 999px;
  background: #edf5ff;
  color: var(--wl-primary);
}

.actions {
  white-space: nowrap;
}

.detail-panel {
  align-self: start;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}

.detail-grid article {
  padding: 16px;
  border-radius: 16px;
  background: var(--wl-bg-soft);
  border: 1px solid var(--wl-line);
}

.detail-grid span {
  display: block;
  color: var(--wl-text-soft);
  margin-bottom: 10px;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
}

.detail-tags span {
  padding: 7px 12px;
  border-radius: 999px;
  background: var(--wl-primary-soft);
  color: var(--wl-primary);
}

.mini-table {
  display: grid;
  gap: 10px;
}

.mini-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 14px 16px;
  border-radius: 14px;
  background: rgba(244, 247, 251, 0.92);
  border: 1px solid var(--wl-line);
}

.upload-grid {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 20px;
}

.dropzone {
  min-height: 320px;
  border: 1px dashed var(--wl-line-strong);
  border-radius: 24px;
  background: linear-gradient(180deg, rgba(233, 241, 251, 0.7), rgba(255, 255, 255, 0.92));
  display: grid;
  place-items: center;
  text-align: center;
  padding: 24px;
  cursor: pointer;
  gap: 12px;
}

.dropzone.active {
  border-color: var(--wl-primary);
  box-shadow: 0 0 0 4px rgba(79, 134, 198, 0.14);
}

.dropzone.filled {
  background: linear-gradient(180deg, rgba(225, 237, 250, 0.95), rgba(255, 255, 255, 0.96));
}

.category-manager,
.cover-uploader {
  display: grid;
  gap: 12px;
}

.category-inline {
  display: flex;
  gap: 12px;
}

.category-dropdown-trigger {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border: 1px solid var(--wl-line);
  border-radius: 16px;
  background: rgba(248, 251, 255, 0.95);
  color: var(--wl-primary);
  cursor: pointer;
}

.category-dropdown-panel {
  display: grid;
  gap: 12px;
  padding: 14px;
  border: 1px solid var(--wl-line);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.96);
}

.category-tags {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.category-tag {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(233, 241, 251, 0.9);
  color: var(--wl-primary);
}

.category-tag button {
  border: none;
  background: transparent;
  color: inherit;
  cursor: pointer;
  padding: 0;
  line-height: 1;
}

.hidden-input {
  display: none;
}

.dropzone-icon {
  width: 78px;
  height: 78px;
  border-radius: 22px;
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  color: white;
  display: grid;
  place-items: center;
  font-size: 24px;
  font-weight: 700;
}

.small-btn {
  padding: 10px 14px;
}

.danger {
  color: #b53a42;
}

.cover-title {
  color: var(--wl-text-soft);
  font-size: 14px;
}

.cover-panel {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 16px;
  padding: 16px;
  border: 1px solid var(--wl-line);
  border-radius: 18px;
}

.cover-preview {
  min-height: 220px;
  border-radius: 16px;
  border: 1px dashed var(--wl-line-strong);
  background: linear-gradient(180deg, rgba(233, 241, 251, 0.7), rgba(255, 255, 255, 0.92));
  display: grid;
  place-items: center;
  cursor: pointer;
  overflow: hidden;
}

.cover-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-meta {
  display: grid;
  align-content: center;
  gap: 10px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.form-grid .full {
  grid-column: 1 / -1;
}

.toggle-field {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border: 1px solid var(--wl-line);
  border-radius: 16px;
}

.switch {
  width: 60px;
  height: 34px;
  border: none;
  border-radius: 999px;
  background: #d4deea;
  position: relative;
  cursor: pointer;
  transition: 0.2s ease;
}

.switch i {
  position: absolute;
  top: 4px;
  left: 4px;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: white;
  transition: 0.2s ease;
}

.switch.on {
  background: var(--wl-primary);
}

.switch.on i {
  left: 30px;
}

.primary-btn,
.ghost-btn,
.text-btn {
  border: none;
  border-radius: 14px;
  padding: 12px 18px;
  cursor: pointer;
  transition: 0.2s ease;
}

.primary-btn {
  color: white;
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  box-shadow: 0 14px 26px rgba(40, 94, 168, 0.2);
}

.ghost-btn {
  background: rgba(233, 241, 251, 0.76);
  color: var(--wl-primary);
}

.text-btn {
  padding: 0;
  background: transparent;
  color: var(--wl-primary);
}

.primary-btn:hover,
.ghost-btn:hover {
  transform: translateY(-1px);
}

.block {
  width: 100%;
}

.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(15, 36, 61, 0.34);
  display: grid;
  place-items: center;
  padding: 24px;
}

.modal {
  width: min(520px, 100%);
  padding: 24px;
  background: white;
  border-radius: 24px;
  box-shadow: 0 30px 60px rgba(16, 35, 58, 0.2);
  display: grid;
  gap: 16px;
}

.permission-item {
  grid-template-columns: 1fr auto;
}

.empty-card {
  padding: 20px;
  border-radius: 18px;
  background: var(--wl-bg-soft);
  border: 1px dashed var(--wl-line-strong);
  color: var(--wl-text-soft);
}

.flash {
  margin-bottom: 14px;
  padding: 14px 18px;
  border-radius: 16px;
  background: #edf6ef;
  color: var(--wl-success);
  border: 1px solid #b8d9c4;
}

.error-box,
.error-text {
  color: #b53a42;
}

.error-box {
  margin-bottom: 14px;
  padding: 14px 18px;
  border-radius: 16px;
  background: #fff2f3;
  border: 1px solid #f0c3c7;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 1240px) {
  .metrics-grid,
  .page-grid,
  .upload-grid,
  .detail-grid,
  .form-grid,
  .login-panel {
    grid-template-columns: 1fr;
  }

  .admin-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    margin-right: 18px;
  }
}
</style>
