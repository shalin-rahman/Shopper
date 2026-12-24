import { canDeleteShop, canMoveShop } from './admin-tenants.component';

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

describe('canMoveShop', () => {
  it('only moves the data of a shop that cannot sell', () => {
    expect(canMoveShop('suspended')).toBeTrue();
    for (const status of ['active', 'trialing', 'past_due']) {
      expect(canMoveShop(status)).toBeFalse();
    }
  });
});
