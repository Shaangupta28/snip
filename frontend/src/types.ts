export interface Link {
  id: number;
  code: string;
  short_url: string;
  target_url: string;
  created_at: string;
  expires_at: string | null;
  clicks: number;
}

export interface Summary { links: number; clicks_total: number; clicks_7d: number }
export interface NameCount { name: string; clicks: number }
export interface DayCount { date: string; clicks: number }
export interface Stats {
  total_clicks: number;
  period_clicks: number;
  daily: DayCount[];
  referrers: NameCount[];
  devices: NameCount[];
}
