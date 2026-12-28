/** At least five digits, also Bangla ones. Hotlines (16247), two numbers and a name behind the number are fine. */
const PHONE = /^(?:[^0-9\u09E6-\u09EF]*[0-9\u09E6-\u09EF]){5}/;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Which optional contact field is filled in wrongly, if any. */
export function wrongContact(phone: string, email: string): 'phone' | 'email' | null {
  if (phone.trim() && !PHONE.test(phone)) return 'phone';
  if (email.trim() && !EMAIL.test(email.trim())) return 'email';
  return null;
}
