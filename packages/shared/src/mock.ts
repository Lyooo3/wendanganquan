import type {
  AnalyticsFilter,
  DocumentDetail,
  DocumentSummary,
  MetricCard,
  PropagationNode,
  ShareLink,
  ShareVisitRecord,
  TrendPoint,
  UserSummary
} from "./types";

const users: UserSummary[] = [
  { id: "u-li", nickname: "李四", phoneMasked: "138****1122", department: "市场合作部", avatarColor: "#285ea8" },
  { id: "u-zhang", nickname: "张三", phoneMasked: "139****7834", department: "渠道管理组", avatarColor: "#4f86c6" },
  { id: "u-wang", nickname: "王五", phoneMasked: "136****6521", department: "客户成功组", avatarColor: "#2d6f9f" },
  { id: "u-zhao", nickname: "赵六", phoneMasked: "137****9088", department: "政企服务组", avatarColor: "#587fa7" },
  { id: "u-zhou", nickname: "周七", phoneMasked: "135****2256", department: "区域推广组", avatarColor: "#6a90b7" }
];

const documents: DocumentDetail[] = [
  {
    id: "doc-001",
    title: "2026 招生宣传手册",
    category: "招生资料",
    status: "已发布",
    createdAt: "2026-04-22 09:30",
    visits: 1286,
    shares: 93,
    progressRate: 82,
    watermarkEnabled: true,
    coverLabel: "招生封面",
    summary: "用于区域招生说明、家长咨询和宣讲活动的标准对外材料。",
    owner: "宣传中心",
    tags: ["微信传播", "招生", "PDF"]
  },
  {
    id: "doc-002",
    title: "重点项目合作方案",
    category: "商务方案",
    status: "已发布",
    createdAt: "2026-04-18 15:20",
    visits: 842,
    shares: 46,
    progressRate: 68,
    watermarkEnabled: true,
    coverLabel: "项目封面",
    summary: "面向重点客户的合作路径说明，包含服务优势与实施计划。",
    owner: "政企业务部",
    tags: ["政企", "方案", "分享链路"]
  },
  {
    id: "doc-003",
    title: "内部培训课件摘要",
    category: "内部材料",
    status: "草稿",
    createdAt: "2026-04-27 08:50",
    visits: 213,
    shares: 11,
    progressRate: 51,
    watermarkEnabled: false,
    coverLabel: "培训封面",
    summary: "内部宣导资料摘要，用于分组学习和讲解准备。",
    owner: "综合办公室",
    tags: ["培训", "草稿", "内部"]
  }
];

const shareLinks: ShareLink[] = [
  {
    id: "share-root-001",
    documentId: "doc-001",
    token: "WL-DOC001-ROOT-LISI",
    creatorUserId: "u-li",
    creatorName: "李四",
    rootShareId: "share-root-001",
    createdAt: "2026-04-22 10:00",
    expiryLabel: "7天有效",
    visitLimitLabel: "不限次数",
    visits: 418,
    conversions: 96
  },
  {
    id: "share-child-zhang",
    documentId: "doc-001",
    token: "WL-DOC001-CHILD-ZHANG",
    creatorUserId: "u-zhang",
    creatorName: "张三",
    parentShareId: "share-root-001",
    rootShareId: "share-root-001",
    createdAt: "2026-04-22 11:30",
    expiryLabel: "72小时有效",
    visitLimitLabel: "最多120次",
    visits: 155,
    conversions: 41
  },
  {
    id: "share-child-wang",
    documentId: "doc-001",
    token: "WL-DOC001-CHILD-WANG",
    creatorUserId: "u-wang",
    creatorName: "王五",
    parentShareId: "share-child-zhang",
    rootShareId: "share-root-001",
    createdAt: "2026-04-23 08:10",
    expiryLabel: "48小时有效",
    visitLimitLabel: "最多60次",
    visits: 79,
    conversions: 19
  },
  {
    id: "share-root-002",
    documentId: "doc-002",
    token: "WL-DOC002-ROOT-ZHAO",
    creatorUserId: "u-zhao",
    creatorName: "赵六",
    rootShareId: "share-root-002",
    createdAt: "2026-04-18 16:00",
    expiryLabel: "14天有效",
    visitLimitLabel: "不限次数",
    visits: 233,
    conversions: 48
  }
];

const shareVisits: ShareVisitRecord[] = [
  {
    id: "visit-001",
    shareId: "share-root-001",
    viewerUserId: "u-zhang",
    viewerName: "张三",
    sourceName: "李四",
    openedAt: "2026-04-22 10:28",
    durationMinutes: 12,
    lastPage: 18
  },
  {
    id: "visit-002",
    shareId: "share-child-zhang",
    viewerUserId: "u-wang",
    viewerName: "王五",
    sourceName: "张三",
    openedAt: "2026-04-22 11:56",
    durationMinutes: 8,
    lastPage: 14
  },
  {
    id: "visit-003",
    shareId: "share-child-wang",
    viewerUserId: "u-zhao",
    viewerName: "赵六",
    sourceName: "王五",
    openedAt: "2026-04-23 08:43",
    durationMinutes: 9,
    lastPage: 16
  },
  {
    id: "visit-004",
    shareId: "share-root-002",
    viewerUserId: "u-li",
    viewerName: "李四",
    sourceName: "赵六",
    openedAt: "2026-04-19 09:02",
    durationMinutes: 15,
    lastPage: 20
  }
];

const propagationTree: PropagationNode = {
  id: "node-li",
  userId: "u-li",
  name: "李四",
  label: "初始分发人",
  shares: 28,
  visits: 418,
  conversionRate: 23.1,
  openedAt: "2026-04-22 10:00",
  children: [
    {
      id: "node-zhang",
      userId: "u-zhang",
      name: "张三",
      label: "一级传播",
      shares: 12,
      visits: 155,
      conversionRate: 26.4,
      openedAt: "2026-04-22 11:30",
      children: [
        {
          id: "node-wang",
          userId: "u-wang",
          name: "王五",
          label: "二级传播",
          shares: 6,
          visits: 79,
          conversionRate: 24.1,
          openedAt: "2026-04-23 08:10",
          children: [
            {
              id: "node-zhao",
              userId: "u-zhao",
              name: "赵六",
              label: "三级传播",
              shares: 4,
              visits: 33,
              conversionRate: 19.7,
              openedAt: "2026-04-23 10:50",
              children: []
            }
          ]
        }
      ]
    },
    {
      id: "node-zhou",
      userId: "u-zhou",
      name: "周七",
      label: "一级传播",
      shares: 9,
      visits: 101,
      conversionRate: 18.6,
      openedAt: "2026-04-22 13:42",
      children: []
    }
  ]
};

const trendSeriesMap: Record<string, TrendPoint[]> = {
  "7天": [
    { label: "04-22", visits: 120, shares: 20, conversions: 12 },
    { label: "04-23", visits: 160, shares: 24, conversions: 16 },
    { label: "04-24", visits: 186, shares: 18, conversions: 11 },
    { label: "04-25", visits: 208, shares: 27, conversions: 19 },
    { label: "04-26", visits: 172, shares: 22, conversions: 15 },
    { label: "04-27", visits: 229, shares: 29, conversions: 21 },
    { label: "04-28", visits: 244, shares: 31, conversions: 24 }
  ],
  "30天": [
    { label: "第1周", visits: 482, shares: 61, conversions: 38 },
    { label: "第2周", visits: 615, shares: 84, conversions: 49 },
    { label: "第3周", visits: 733, shares: 98, conversions: 58 },
    { label: "第4周", visits: 811, shares: 103, conversions: 66 }
  ],
  "本月": [
    { label: "04-01", visits: 88, shares: 12, conversions: 7 },
    { label: "04-08", visits: 144, shares: 18, conversions: 11 },
    { label: "04-15", visits: 203, shares: 25, conversions: 16 },
    { label: "04-22", visits: 271, shares: 31, conversions: 22 },
    { label: "04-28", visits: 244, shares: 31, conversions: 24 }
  ]
};

const overviewMap: Record<string, MetricCard[]> = {
  default: [
    { id: "visitors", label: "访问人数", value: "1,286", trend: "+12.8%" },
    { id: "shares", label: "分享次数", value: "93", trend: "+8.4%" },
    { id: "layers", label: "传播层级", value: "4层", trend: "较昨日+1层" },
    { id: "conversion", label: "转化率", value: "23.1%", trend: "+2.6%" }
  ],
  "doc-002": [
    { id: "visitors", label: "访问人数", value: "842", trend: "+7.2%" },
    { id: "shares", label: "分享次数", value: "46", trend: "+3.1%" },
    { id: "layers", label: "传播层级", value: "2层", trend: "维持稳定" },
    { id: "conversion", label: "转化率", value: "17.8%", trend: "+1.2%" }
  ]
};

export function wait<T>(data: T, timeout = 220): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(data), timeout));
}

export function getUsers() {
  return users;
}

export function getDocuments() {
  return documents;
}

export function getDocumentById(id: string) {
  return documents.find((item) => item.id === id) ?? documents[0];
}

export function getShareLinksByDocument(documentId: string) {
  return shareLinks.filter((item) => item.documentId === documentId);
}

export function getAllShareLinks() {
  return shareLinks;
}

export function getShareVisitsByShare(shareId: string) {
  return shareVisits.filter((item) => item.shareId === shareId);
}

export function getOverviewMetrics(filters: AnalyticsFilter) {
  return overviewMap[filters.documentId] ?? overviewMap.default;
}

export function getTrendSeries(filters: AnalyticsFilter) {
  return trendSeriesMap[filters.dateRange] ?? trendSeriesMap["7天"];
}

export function getPropagationTree() {
  return propagationTree;
}

export function getTopUsers() {
  return [
    { name: "李四", department: "市场合作部", shares: 28, visits: 418, score: "A+" },
    { name: "张三", department: "渠道管理组", shares: 12, visits: 155, score: "A" },
    { name: "周七", department: "区域推广组", shares: 9, visits: 101, score: "B+" },
    { name: "王五", department: "客户成功组", shares: 6, visits: 79, score: "B" }
  ];
}

export function getTopDocuments() {
  return documents
    .slice()
    .sort((a, b) => b.visits - a.visits)
    .map((item) => ({
      id: item.id,
      title: item.title,
      visits: item.visits,
      shares: item.shares,
      depth: item.id === "doc-001" ? "4层" : item.id === "doc-002" ? "2层" : "1层"
    }));
}

export function generateShareToken(documentId: string, creatorName: string) {
  const seed = Math.random().toString(36).slice(2, 8).toUpperCase();
  return `WL-${documentId.toUpperCase()}-${creatorName.toUpperCase()}-${seed}`;
}
