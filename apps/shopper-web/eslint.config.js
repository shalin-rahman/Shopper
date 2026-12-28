// The recommended Angular rules and the template accessibility rules. No formatting rules.
const angular = require('@angular-eslint/eslint-plugin');
const template = require('@angular-eslint/eslint-plugin-template');
const templateParser = require('@angular-eslint/template-parser');
const tsParser = require('@typescript-eslint/parser');

module.exports = [
  { ignores: ['dist/', '.angular/', 'coverage/', 'playwright-report/', 'test-results/'] },
  {
    files: ['src/**/*.ts'],
    languageOptions: { parser: tsParser },
    plugins: { '@angular-eslint': angular },
    // Checks the templates written inside components as well.
    processor: template.processors['extract-inline-html'],
    rules: {
      ...angular.configs.recommended.rules,
      '@angular-eslint/no-host-metadata-property': ['error', { allowStatic: true }],
    },
  },
  {
    files: ['src/**/*.html'],
    languageOptions: { parser: templateParser },
    plugins: { '@angular-eslint/template': template },
    rules: {
      ...template.configs.recommended.rules,
      ...template.configs.accessibility.rules,
      // `!= null` is the short check for null and undefined.
      '@angular-eslint/template/eqeqeq': ['error', { allowNullOrUndefined: true }],
    },
  },
];
