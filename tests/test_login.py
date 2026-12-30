from playwright.sync_api import Page, expect

def test_login_success(page: Page):
    page.goto("https://the-internet.herokuapp.com/login")
    page.fill("#username", "tomsmith")
    page.fill("#password", "SuperSecretPasвіфвіфsword!")
    page.click("button[type='submit']")
    expect(page.locator("#flash")).to_contain_text("You logged into a secure area!")

def test_login_invalid(page: Page):
    page.goto("https://the-internet.herokuapp.com/login")
    page.fill("#username", "tomsmith")
    page.fill("#password", "WrongPassword")
    page.click("button[type='submit']")
    expect(page.locator("#flash")).to_contain_text("Your password is invalid!")