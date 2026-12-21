// Two-step sign-in (PRD ACC-10, ADR-0031): the answers of auth-svc

/** The password was right, and more is needed. Nobody is signed in yet. */
export interface SecondStep {
  second_step: 'code' | 'setup'
  challenge: string
  expires_in: number
  secret: string | null        // for a setup
  otpauth_uri: string | null   // for a setup: what the QR code holds
}

export interface SecondFactorStatus {
  enabled: boolean
  required: boolean
  enrolled_at: string | null
  recovery_codes_left: number
}
