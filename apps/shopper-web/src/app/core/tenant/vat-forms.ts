import { TenantSettingsDto } from './tenant-settings.service';

/** The Mushak forms a shop may tick (D45). 6.3 and 6.7 are always on for a VAT registered shop. */
export const VAT_FORMS = ['6.1', '6.2.1', '6.5', '6.10'] as const;
export type VatForm = (typeof VAT_FORMS)[number];
export const DEFAULT_VAT_FORMS: VatForm[] = ['6.2.1', '6.10'];
export const ADDRESS_ON_63 = ['registered_branch', 'registered', 'branch'] as const;
export type AddressOn63 = (typeof ADDRESS_ON_63)[number];

/** Whether the shop's menus offer a form: it is VAT registered and ticked it. */
export function usesVatForm(settings: TenantSettingsDto | null, form: VatForm): boolean {
  return !!settings?.vat_registered && (settings.vat_forms ?? DEFAULT_VAT_FORMS).includes(form);
}
