export type UserSummary = {
  id: string;
  nickname: string;
  phoneMasked: string;
  department: string;
  avatarColor: string;
};

export type DocumentStatus = "草稿" | "已发布" | "已下线";

export type DocumentSummary = {
  id: string;
  title: string;
  category: string;
  status: DocumentStatus;
  createdAt: string;
  visits: number;
  shares: number;
  progressRate: number;
  watermarkEnabled: boolean;
};

export type DocumentDetail = DocumentSummary & {
  coverLabel: string;
  summary: string;
  owner: string;
  requireWechatLogin: boolean;
  allowForward: boolean;
  accessStartAt?: string | null;
  accessEndAt?: string | null;
  visitLimit?: number | null;
  tags: string[];
};

export type ShareLink = {
  id: string;
  documentId: string;
  creatorUserId?: string | null;
  token: string;
  creatorName: string;
  shareType: "root" | "child";
  parentShareId?: string | null;
  rootShareId?: string | null;
  createdAt: string;
  expiryLabel: string;
  visitLimitLabel: string;
  visits: number;
  conversions: number;
  viewerUrl: string;
};

export type ShareVisitRecord = {
  id: string;
  shareId?: string | null;
  viewerUserId?: string | null;
  viewerName: string;
  sourceName: string;
  openedAt: string;
  durationMinutes: number;
  lastPage: number;
};

export type PropagationNode = {
  id: string;
  userId?: string | null;
  name: string;
  label: string;
  shares: number;
  visits: number;
  conversionRate: number;
  openedAt: string;
  children?: PropagationNode[];
};

export type AnalyticsFilter = {
  dateRange: string;
  documentId?: string;
};

export type MetricCard = {
  id: string;
  label: string;
  value: string;
  trend: string;
};

export type TrendPoint = {
  label: string;
  visits: number;
  shares: number;
  conversions: number;
};
