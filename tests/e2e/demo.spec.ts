import { test, expect } from '@playwright/test';

test('demo workbench happy path', async ({ page }) => {
  await page.goto('/');

  await expect(page.getByText('База знань')).toBeVisible();
  await page.getByText('Створення рецепту (команда агентів)').click();

  await page.getByRole('button', { name: 'Запустити' }).click();
  await expect(page.getByText('Demo report')).toBeVisible();

  const saveButton = page.getByRole('button', { name: 'Зберегти' });
  await expect(saveButton).toBeDisabled();

  await page.getByLabel('Рецензент').fill('Tester');
  await page.getByLabel('Підтверджую').check();
  await expect(saveButton).toBeEnabled();
});
