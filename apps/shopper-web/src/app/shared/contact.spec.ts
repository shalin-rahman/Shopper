import { wrongContact } from './contact';

describe('wrongContact', () => {
  it('accepts empty fields and real numbers and addresses', () => {
    expect(wrongContact('', ' ')).toBeNull();
    for (const phone of ['01712345678', '+880 1712-345678', '(02) 9551234', '০১৭১২৩৪৫৬৭৮', '01712345678, 01812345678']) {
      expect(wrongContact(phone, 'a.b@shop.com.bd')).withContext(phone).toBeNull();
    }
  });

  it('names the wrong field', () => {
    expect(wrongContact('call Rahim', '')).toBe('phone');
    expect(wrongContact('0171', '')).toBe('phone');
    expect(wrongContact('', 'rahim@shop')).toBe('email');
    expect(wrongContact('', 'rahim shop.com')).toBe('email');
  });
});
