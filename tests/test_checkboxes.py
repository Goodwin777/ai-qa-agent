from playwright.sync_api import Page, expect

def test_checkboxes_default_state(page: Page):
    page.goto("https://the-internet.herokuapp.com/checkboxes")
    checkboxes = page.locator("input[type='checkbox']")
    expect(checkboxes.nth(0)).not_to_be_checked()
    expect(checkboxes.nth(1)).to_be_checked()

def test_first_checkbox_toggle(page: Page):
    page.goto("https://the-internet.herokuapp.com/checkboxes")
    checkboxes = page.locator("input[type='checkbox']")
    expect(checkboxes.nth(0)).not_to_be_checked()
    checkboxes.nth(0).click()
    expect(checkboxes.nth(0)).to_be_checked()
