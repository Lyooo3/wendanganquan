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

const API_BASE_URL = "http://localhost:8000";

type HttpMethod = "GET" | "POST" | "PUT";

function statusLabel(status: string): DocumentSummary["status"] {
  if (status === "published") return "已发布";
  if (status === "offline") return "已下线";
  return "草稿";
}

function formatDateTime(value: string | null | undefined) {
  if (!value) return "";
  return value.replace("T", " ").slice(0, 19);
}

async function request<T>(
  path: string,
  options?: { method?: HttpMethod; body?: unknown; headers?: Record<string, string> }
): Promise<T> {
  const headers = new Headers(options?.headers ?? {});
  const isFormData = typeof FormData !== "undefined" && options?.body instanceof FormData;
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: options?.method ?? "GET",
    headers,
    body: isFormData
      ? (options?.body as FormData)
      : options?.body
        ? JSON.stringify(options.body)
        : undefined
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `请求失败: ${response.status}`);
  }

  return (await response.json()) as T;
}

function mapUser(data: any): UserSummary {
  return {
    id: String(data.id),
    nickname: data.nickname,
    phoneMasked: data.phone_masked ?? "",
    department: data.department ?? "",
    avatarColor: data.avatar_color ?? "#4f86c6"
  };
}

function mapDocumentSummary(data: any): DocumentSummary {
  return {
    id: String(data.id),
    title: data.title,
    category: data.category,
    status: statusLabel(data.status),
    createdAt: formatDateTime(data.created_at),
    visits: data.visits ?? 0,
    shares: data.shares ?? 0,
    progressRate: data.progress_rate ?? 0,
    watermarkEnabled: Boolean(data.watermark_enabled)
  };
}

function mapDocumentDetail(data: any): DocumentDetail {
  const summary = mapDocumentSummary(data);
  return {
    ...summary,
    coverLabel: data.cover_label ?? "",
    summary: data.summary ?? "",
    owner: data.owner_name ?? "",
    requireWechatLogin: Boolean(data.require_wechat_login),
    allowForward: Boolean(data.allow_forward),
    accessStartAt: data.access_start_at ?? null,
    accessEndAt: data.access_end_at ?? null,
    visitLimit: data.visit_limit ?? null,
    tags: data.tags ?? []
  };
}

function mapShareLink(data: any): ShareLink {
  return {
    id: String(data.id),
    documentId: String(data.document_id),
    creatorUserId: data.creator_user_id ? String(data.creator_user_id) : null,
    token: data.token,
    creatorName: data.creator_name,
    shareType: data.share_type,
    parentShareId: data.parent_share_id ? String(data.parent_share_id) : null,
    rootShareId: data.root_share_id ? String(data.root_share_id) : null,
    createdAt: formatDateTime(data.created_at),
    expiryLabel: data.expiry_label,
    visitLimitLabel: data.visit_limit_label,
    visits: data.visit_count ?? 0,
    conversions: data.conversion_count ?? 0,
    viewerUrl: data.viewer_url
  };
}

function mapShareVisitRecord(data: any): ShareVisitRecord {
  return {
    id: String(data.id),
    shareId: data.share_id ? String(data.share_id) : null,
    viewerUserId: data.viewer_user_id ? String(data.viewer_user_id) : null,
    viewerName: data.viewer_name,
    sourceName: data.source_name,
    openedAt: formatDateTime(data.opened_at),
    durationMinutes: data.duration_minutes ?? 0,
    lastPage: data.last_page ?? 1
  };
}

function mapMetricCard(data: any): MetricCard {
  return {
    id: data.id,
    label: data.label,
    value: data.value,
    trend: data.trend
  };
}

function mapTrendPoint(data: any): TrendPoint {
  return {
    label: data.label,
    visits: data.visits,
    shares: data.shares,
    conversions: data.conversions
  };
}

function mapPropagationNode(data: any): PropagationNode {
  return {
    id: String(data.id),
    userId: data.user_id ? String(data.user_id) : null,
    name: data.name,
    label: data.label,
    shares: data.shares,
    visits: data.visits,
    conversionRate: data.conversion_rate,
    openedAt: formatDateTime(data.opened_at),
    children: (data.children ?? []).map(mapPropagationNode)
  };
}

function parseTokenInput(tokenOrUrl: string) {
  if (!tokenOrUrl.includes("http")) return tokenOrUrl;
  try {
    const url = new URL(tokenOrUrl);
    return (
      url.searchParams.get("share_token") ??
      url.searchParams.get("shareToken") ??
      url.searchParams.get("token") ??
      tokenOrUrl
    );
  } catch {
    return tokenOrUrl;
  }
}

export const AuthApi = {
  async getWechatAuthUrl() {
    const data = await request<{ url: string }>("/api/auth/wechat/url");
    return data.url;
  },
  async mockLoginByShareToken(token: string) {
    const data = await request<{ user: any; session_token: string }>("/api/auth/mock-login", {
      method: "POST",
      body: { token }
    });
    return mapUser(data.user);
  },
  async getCurrentUser(): Promise<UserSummary> {
    const data = await request<any>("/api/auth/me");
    return mapUser(data);
  }
};

export const DocumentApi = {
  async listDocuments(): Promise<DocumentSummary[]> {
    const data = await request<any[]>("/api/documents");
    return data.map(mapDocumentSummary);
  },
  async getDocumentDetail(id: string): Promise<DocumentDetail> {
    const data = await request<any>(`/api/documents/${id}`);
    return mapDocumentDetail(data);
  },
  async createDocument(payload: Partial<DocumentDetail>) {
    const data = await request<any>("/api/documents", {
      method: "POST",
      body: {
        title: payload.title ?? "新建文档",
        category: payload.category ?? "未分类",
        summary: payload.summary ?? "",
        cover_label: payload.coverLabel ?? "标准封面",
        owner_name: payload.owner ?? "系统管理员",
        watermark_enabled: payload.watermarkEnabled ?? true,
        require_wechat_login: payload.requireWechatLogin ?? true,
        allow_forward: payload.allowForward ?? true,
        visit_limit: payload.visitLimit ?? null,
        tags: payload.tags ?? [],
        status: "draft",
        file_key: null
      }
    });
    return mapDocumentDetail(data);
  },
  async uploadDocument(file: File, payload: Partial<DocumentDetail>, coverImage?: File | null) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", payload.title ?? "");
    formData.append("category", payload.category ?? "未分类");
    formData.append("summary", payload.summary ?? "");
    formData.append("cover_label", payload.coverLabel ?? "");
    formData.append("owner_name", payload.owner ?? "");
    formData.append("watermark_enabled", String(payload.watermarkEnabled ?? true));
    formData.append("require_wechat_login", String(payload.requireWechatLogin ?? true));
    formData.append("allow_forward", String(payload.allowForward ?? true));
    if (coverImage) {
      formData.append("cover_image", coverImage);
    }

    const data = await request<any>("/api/documents/upload", {
      method: "POST",
      body: formData
    });
    return mapDocumentDetail(data);
  },
  async updateDocument(id: string, payload: Partial<DocumentDetail>) {
    const body: Record<string, unknown> = {};
    if (payload.title !== undefined) body.title = payload.title;
    if (payload.category !== undefined) body.category = payload.category;
    if (payload.summary !== undefined) body.summary = payload.summary;
    if (payload.coverLabel !== undefined) body.cover_label = payload.coverLabel;
    if (payload.owner !== undefined) body.owner_name = payload.owner;
    if (payload.watermarkEnabled !== undefined) body.watermark_enabled = payload.watermarkEnabled;
    if (payload.requireWechatLogin !== undefined) body.require_wechat_login = payload.requireWechatLogin;
    if (payload.allowForward !== undefined) body.allow_forward = payload.allowForward;
    if (payload.visitLimit !== undefined) body.visit_limit = payload.visitLimit;
    if (payload.tags !== undefined) body.tags = payload.tags;

    const data = await request<any>(`/api/documents/${id}`, {
      method: "PUT",
      body
    });
    return mapDocumentDetail(data);
  }
};

export const ShareApi = {
  async listDocumentShares(documentId: string): Promise<ShareLink[]> {
    const data = await request<any[]>(`/api/shares?document_id=${documentId}`);
    return data.map(mapShareLink);
  },
  async createRootShare(documentId: string, config: { expiryLabel: string; visitLimitLabel: string }) {
    const data = await request<any>(`/api/shares/root/${documentId}`, {
      method: "POST",
      body: {
        expiry_label: config.expiryLabel,
        visit_limit_label: config.visitLimitLabel
      }
    });
    return mapShareLink(data);
  },
  async createChildShare(documentId: string, parentShareId: string) {
    const data = await request<any>(`/api/shares/child/${documentId}/${parentShareId}`, {
      method: "POST"
    });
    return mapShareLink(data);
  },
  async getShareDetail(tokenOrUrl: string) {
    const token = parseTokenInput(tokenOrUrl);
    const data = await request<any>(`/api/shares/token/${encodeURIComponent(token)}`);
    return mapShareLink(data);
  },
  async listShareVisits(shareId: string): Promise<ShareVisitRecord[]> {
    const data = await request<any[]>(`/api/shares/${shareId}/visits`);
    return data.map(mapShareVisitRecord);
  }
};

export const AnalyticsApi = {
  async getOverviewMetrics(filters: AnalyticsFilter): Promise<MetricCard[]> {
    const documentId = filters.documentId ? `?document_id=${filters.documentId}` : "";
    const data = await request<any[]>(`/api/analytics/overview${documentId}`);
    return data.map(mapMetricCard);
  },
  async getTrendSeries(filters: AnalyticsFilter): Promise<TrendPoint[]> {
    const params = new URLSearchParams();
    params.set("date_range", filters.dateRange);
    if (filters.documentId) params.set("document_id", filters.documentId);
    const data = await request<any[]>(`/api/analytics/trends?${params.toString()}`);
    return data.map(mapTrendPoint);
  },
  async getPropagationTree(documentId: string, _filters: AnalyticsFilter): Promise<PropagationNode> {
    const query = documentId ? `?document_id=${documentId}` : "";
    const data = await request<any>(`/api/analytics/propagation-tree${query}`);
    return mapPropagationNode(data);
  },
  async getTopUsers(filters: AnalyticsFilter) {
    const query = filters.documentId ? `?document_id=${filters.documentId}` : "";
    return request<Array<{ name: string; department: string; shares: number; visits: number; score: string }>>(
      `/api/analytics/top-users${query}`
    );
  },
  async getTopDocuments(_filters: AnalyticsFilter) {
    const data = await request<Array<{ id: number | string; title: string; visits: number; shares: number; depth: string }>>(
      "/api/analytics/top-documents"
    );
    return data.map((item) => ({
      ...item,
      id: String(item.id)
    }));
  }
};
