<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import {
  AnalyticsApi,
  DocumentApi,
  type AnalyticsFilter,
  type DocumentSummary,
  type MetricCard,
  type PropagationNode,
  type TrendPoint
} from "@weilian/shared";
import PropagationTreeNode from "./PropagationTreeNode.vue";

type TabKey = "overview" | "tree" | "documents" | "users";

const filters = reactive<AnalyticsFilter>({
  dateRange: "7天",
  documentId: "doc-001"
});

const tabs: Array<{ key: TabKey; label: string }> = [
  { key: "overview", label: "分析首页" },
  { key: "tree", label: "传播链路" },
  { key: "documents", label: "文档分析" },
  { key: "users", label: "用户排行" }
];

const currentTab = ref<TabKey>("overview");
const documents = ref<DocumentSummary[]>([]);
const metrics = ref<MetricCard[]>([]);
const trends = ref<TrendPoint[]>([]);
const treeRoot = ref<PropagationNode | null>(null);
const activeNode = ref<PropagationNode | null>(null);
const topUsers = ref<Array<{ name: string; department: string; shares: number; visits: number; score: string }>>([]);
const topDocuments = ref<Array<{ id: string; title: string; visits: number; shares: number; depth: string }>>([]);

const trendMax = computed(() => Math.max(...trends.value.map((item) => item.visits), 1));

async function refreshDashboard() {
  const [docList, overview, trendList, root, userRanks, docRanks] = await Promise.all([
    DocumentApi.listDocuments(),
    AnalyticsApi.getOverviewMetrics(filters),
    AnalyticsApi.getTrendSeries(filters),
    AnalyticsApi.getPropagationTree(filters.documentId ?? "", filters),
    AnalyticsApi.getTopUsers(filters),
    AnalyticsApi.getTopDocuments(filters)
  ]);
  documents.value = docList;
  metrics.value = overview;
  trends.value = trendList;
  treeRoot.value = root;
  activeNode.value = root;
  topUsers.value = userRanks;
  topDocuments.value = docRanks;
}

function selectNode(node: PropagationNode) {
  activeNode.value = node;
}

onMounted(() => {
  void refreshDashboard();
});
</script>

<template>
  <div class="analytics-shell">
    <header class="hero">
      <div>
        <span class="eyebrow">微链文档 · 数据分析后台</span>
        <h1>传播链路分析</h1>
        <p>围绕访问人数、传播层级、转化表现和高价值用户构建统一分析视图。</p>
      </div>
      <div class="hero-actions">
        <select v-model="filters.dateRange" @change="refreshDashboard">
          <option>7天</option>
          <option>30天</option>
          <option>本月</option>
        </select>
        <select v-model="filters.documentId" @change="refreshDashboard">
          <option v-for="doc in documents" :key="doc.id" :value="doc.id">{{ doc.title }}</option>
        </select>
      </div>
    </header>

    <div class="tab-row">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        :class="['tab-btn', { active: currentTab === tab.key }]"
        @click="currentTab = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <section class="metrics-grid">
      <article v-for="metric in metrics" :key="metric.id" class="metric-card">
        <span>{{ metric.label }}</span>
        <strong>{{ metric.value }}</strong>
        <small>{{ metric.trend }}</small>
      </article>
    </section>

    <section v-if="currentTab === 'overview'" class="content-grid">
      <div class="panel chart-panel">
        <div class="panel-head">
          <div>
            <h3>访问 / 分享 / 转化趋势</h3>
            <p>切换顶部筛选后，图表数据会跟随 mock 接口刷新。</p>
          </div>
        </div>
        <div class="trend-grid">
          <div v-for="point in trends" :key="point.label" class="trend-col">
            <div class="trend-stack">
              <i class="visits" :style="{ height: `${(point.visits / trendMax) * 100}%` }" />
              <i class="shares" :style="{ height: `${(point.shares / trendMax) * 100}%` }" />
              <i class="conversions" :style="{ height: `${(point.conversions / trendMax) * 100}%` }" />
            </div>
            <small>{{ point.label }}</small>
          </div>
        </div>
      </div>

      <div class="panel spotlight-panel">
        <div class="panel-head">
          <div>
            <h3>传播树摘要</h3>
            <p>层级清晰展示主路径和高转化节点</p>
          </div>
        </div>
        <div class="spotlight-list">
          <article class="spotlight-item">
            <strong>主扩散路径</strong>
            <span>李四 → 张三 → 王五 → 赵六</span>
          </article>
          <article class="spotlight-item">
            <strong>高转化节点</strong>
            <span>{{ activeNode?.name }} · {{ activeNode?.conversionRate }}%</span>
          </article>
          <article class="spotlight-item">
            <strong>当前筛选文档</strong>
            <span>{{ documents.find((item) => item.id === filters.documentId)?.title }}</span>
          </article>
        </div>
      </div>
    </section>

    <section v-else-if="currentTab === 'tree'" class="content-grid">
      <div class="panel tree-panel">
        <div class="panel-head">
          <div>
            <h3>传播树</h3>
            <p>点击节点联动右侧详情卡</p>
          </div>
        </div>
        <PropagationTreeNode
          v-if="treeRoot"
          :node="treeRoot"
          :active-id="activeNode?.id ?? ''"
          @select="selectNode"
        />
      </div>

      <div class="panel detail-panel" v-if="activeNode">
        <div class="panel-head">
          <div>
            <h3>{{ activeNode.name }}</h3>
            <p>{{ activeNode.label }}</p>
          </div>
        </div>
        <div class="detail-grid">
          <article>
            <span>分享次数</span>
            <strong>{{ activeNode.shares }}</strong>
          </article>
          <article>
            <span>带来访问</span>
            <strong>{{ activeNode.visits }}</strong>
          </article>
          <article>
            <span>转化率</span>
            <strong>{{ activeNode.conversionRate }}%</strong>
          </article>
          <article>
            <span>最近访问</span>
            <strong>{{ activeNode.openedAt }}</strong>
          </article>
        </div>
      </div>
    </section>

    <section v-else-if="currentTab === 'documents'" class="content-grid">
      <div class="panel table-panel wide">
        <div class="panel-head">
          <div>
            <h3>文档分析榜单</h3>
            <p>按热度、分享量和传播深度综合排序</p>
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>文档名称</th>
              <th>访问量</th>
              <th>分享量</th>
              <th>传播深度</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in topDocuments" :key="item.id">
              <td>{{ item.title }}</td>
              <td>{{ item.visits }}</td>
              <td>{{ item.shares }}</td>
              <td>{{ item.depth }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-else class="content-grid">
      <div class="panel table-panel wide">
        <div class="panel-head">
          <div>
            <h3>传播用户排行榜</h3>
            <p>识别高价值用户和关键传播节点</p>
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>用户</th>
              <th>部门</th>
              <th>分享次数</th>
              <th>带来访问</th>
              <th>价值等级</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in topUsers" :key="item.name">
              <td>{{ item.name }}</td>
              <td>{{ item.department }}</td>
              <td>{{ item.shares }}</td>
              <td>{{ item.visits }}</td>
              <td><span class="score-badge">{{ item.score }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.analytics-shell {
  height: 100vh;
  overflow: auto;
  padding: 24px;
}

.hero,
.metric-card,
.panel {
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(217, 228, 240, 0.96);
  border-radius: 26px;
  box-shadow: 0 18px 40px rgba(32, 78, 130, 0.08);
}

.hero {
  padding: 28px;
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 18px;
}

.eyebrow {
  display: inline-block;
  padding: 6px 12px;
  border-radius: 999px;
  color: var(--wl-primary);
  background: var(--wl-primary-soft);
  margin-bottom: 18px;
}

.hero h1 {
  margin: 0 0 10px;
  font-size: 34px;
}

.hero p,
.panel-head p,
.metric-card span,
.spotlight-item span {
  color: var(--wl-text-soft);
}

.hero-actions,
.tab-row {
  display: flex;
  gap: 12px;
}

select {
  border: 1px solid var(--wl-line);
  border-radius: 14px;
  padding: 12px 14px;
  background: white;
}

.tab-row {
  margin: 18px 0;
}

.tab-btn {
  border: none;
  border-radius: 16px;
  background: rgba(233, 241, 251, 0.74);
  color: var(--wl-primary);
  padding: 12px 18px;
  cursor: pointer;
}

.tab-btn.active {
  background: linear-gradient(135deg, var(--wl-primary), var(--wl-accent));
  color: white;
  box-shadow: 0 12px 20px rgba(40, 94, 168, 0.15);
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.metric-card {
  padding: 20px;
}

.metric-card strong {
  display: block;
  margin: 12px 0 8px;
  font-size: 30px;
}

.content-grid {
  margin-top: 18px;
  display: grid;
  grid-template-columns: 1.25fr 0.75fr;
  gap: 18px;
}

.wide {
  grid-column: 1 / -1;
}

.panel {
  padding: 22px;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: start;
  margin-bottom: 18px;
}

.panel-head h3 {
  margin: 0 0 8px;
  font-size: 22px;
}

.trend-grid {
  min-height: 300px;
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 18px;
  align-items: end;
  padding: 18px;
  border-radius: 20px;
  background: linear-gradient(180deg, rgba(241, 246, 252, 0.8), rgba(255, 255, 255, 0.9));
}

.trend-col {
  display: grid;
  justify-items: center;
  gap: 10px;
}

.trend-stack {
  width: 100%;
  height: 220px;
  display: flex;
  align-items: end;
  justify-content: center;
  gap: 6px;
}

.trend-stack i {
  width: 18px;
  min-height: 14px;
  border-radius: 999px 999px 4px 4px;
}

.trend-stack .visits {
  background: linear-gradient(180deg, var(--wl-primary), #77a6d9);
}

.trend-stack .shares {
  background: linear-gradient(180deg, #82b0de, #cae0f4);
}

.trend-stack .conversions {
  background: linear-gradient(180deg, #4f86c6, #9bc1e6);
  opacity: 0.72;
}

.spotlight-list,
.detail-grid {
  display: grid;
  gap: 14px;
}

.spotlight-item,
.detail-grid article {
  padding: 16px;
  border-radius: 18px;
  background: var(--wl-bg-soft);
  border: 1px solid var(--wl-line);
}

.detail-grid {
  grid-template-columns: repeat(2, 1fr);
}

.detail-grid span {
  display: block;
  color: var(--wl-text-soft);
  margin-bottom: 8px;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  text-align: left;
  padding: 16px 12px;
  border-bottom: 1px solid rgba(217, 228, 240, 0.9);
}

.score-badge {
  display: inline-flex;
  padding: 6px 10px;
  border-radius: 999px;
  color: var(--wl-primary);
  background: var(--wl-primary-soft);
}

@media (max-width: 1100px) {
  .hero,
  .metrics-grid,
  .content-grid {
    grid-template-columns: 1fr;
  }

  .hero {
    flex-direction: column;
  }
}
</style>
