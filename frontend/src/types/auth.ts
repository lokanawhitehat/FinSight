export interface AuthenticatedUser {
  user_id: string;
  email: string;
  email_verified: boolean;
  display_name: string | null;
  created_at: string;
}

export interface AuthSession {
  user: AuthenticatedUser;
  csrf_token: string;
}

export interface RegistrationResponse {
  message: string;
}

export interface EmailActionResponse {
  message: string;
}
