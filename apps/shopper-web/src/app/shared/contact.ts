/** One or more phone numbers: digits (also Bangla), spaces and + - ( ) , / between them. */
const PHONE = /^[0-9\u09E6-\u09EF+\-(),/\s]{7,40}$/;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Which optional contact field is filled in wrongly, if any. */
export function wrongContact(phone: string, email: string): 'phone' | 'email' | null {
  if (phone.trim() && !PHONE.test(phone.trim())) return 'phone';
  if (email.trim() && !EMAIL.test(email.trim())) return 'email';
  return null;
}
