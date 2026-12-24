import { readTax, taxForm } from './tax-numbers.component';

describe('readTax', () => {
  it('turns Bangla digits, spaces and hyphens into plain numbers', () => {
    expect(readTax({ bin: '০০০১২৩৪৫৬-০১০১', nid: ' 1234567890 ', tin: '' })).toEqual({
      numbers: { bin: '0001234560101', nid: '1234567890', tin: null }, wrong: null,
    });
  });

  it('names the first number of a wrong length or with letters', () => {
    expect(readTax({ ...taxForm(), nid: '123', tin: '1' }).wrong).toBe('nid');
    expect(readTax({ ...taxForm(), bin: '00012345601A1' }).wrong).toBe('bin');
    for (const nid of ['1234567890', '1234567890123', '12345678901234567']) {
      expect(readTax({ ...taxForm(), nid }).wrong).withContext(nid).toBeNull();
    }
  });
});
