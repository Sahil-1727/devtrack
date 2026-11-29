export type Field = { label: string; value: string | number | null; errors: string[]; choices: [string, string][] | null }
export type Fields = Record<string, Field>
export type Application = { id: number; company: string; role: string; status: string; date_applied: string; location: string | null; job_type: string | null; salary: number | null; source: string | null; notes: string | null }
export type Stats = { total: number; applied: number; interviews: number; offers: number; rejected: number }
export type Pagination = { total: number; page: number; pages: number; has_prev: boolean; has_next: boolean; prev_num: number | null; next_num: number | null; page_numbers: (number | null)[] }
export type Profile = { username: string; email: string; college: string | null; branch: string | null; graduation_year: number | null; cgpa: number | null; backlogs: number | null; internship_count: number | null; project_count: number | null; skills: string[] }
export type Data = {
  stats?: Stats | { total_users: number; total_applications: number };
  applications?: Application[]; status_filter?: string; pagination?: Pagination; search?: string; profile_complete?: number; assistant_enabled?: boolean;
  fields?: Fields; mode?: 'new' | 'edit'; application?: Application;
  profile?: Profile; profile_fields?: Fields; password_fields?: Fields; total_apps?: number;
  code?: number; heading?: string; message?: string;
}
export type Bootstrap = { page: 'home' | 'login' | 'register' | 'dashboard' | 'application' | 'profile' | 'error'; title: string; path: string; csrf: string; authenticated: boolean; user: { username: string; email: string } | null; flashes: { category: string; message: string }[]; data: Data }
