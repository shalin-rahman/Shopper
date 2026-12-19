import { canDeleteShop } from './admin-tenants.component';

describe('canDeleteShop', () => {
  it('lets the owner delete a suspended shop', () => {
    expect(canDeleteShop('suspended', true)).toBeTrue();
  });

  it('keeps an active shop even for the owner', () => {
    expect(canDeleteShop('active', true)).toBeFalse();
  });

  it('refuses anyone who signed in with the admin key only', () => {
    expect(canDeleteShop('suspended', false)).toBeFalse();
  });
});
