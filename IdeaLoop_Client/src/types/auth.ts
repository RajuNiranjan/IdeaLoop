export type Role = "USER" | "ADMIN" | "SUPERADMIN";

export type OAuthProvider = "google" | "microsoft";

export interface OAuthAccount {
  id: string;
  provider: OAuthProvider;
  provider_email: string;
  created_at: string;
}

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
  profile_picture: string | null;
  is_active: boolean;
  is_verified: boolean;
  role: Role;
  last_login_at: string | null;
  created_at: string;
  oauth_accounts: OAuthAccount[];
}

export interface OAuthLoginInit {
  provider: OAuthProvider;
  authorization_url: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token?: string | null;
  token_type: string;
  expires_in: number;
  session_id: string;
  user: AuthUser;
}
