export interface BusinessUserProfile {
  id: string;
  business_id: string;
  business_name: string;
  email: string;
  full_name: string | null;
  role: string;
}

export interface AuthMeResponse {
  auth_user_id: string;
  email: string | null;
  has_membership: boolean;
  business_user: BusinessUserProfile | null;
}

export interface OnboardingPayload {
  business_name: string;
  full_name?: string;
  phone_number?: string;
  gstin?: string;
}
