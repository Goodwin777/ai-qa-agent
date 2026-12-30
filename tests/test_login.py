from playwright.sync_api import Page, expect

def test_valid_login(page: Page):
    page.goto("https://the-internet.herokuapp.com/login")
    page.fill("#username", "tomsmith")
    page.fill("#password", "WrongPasswordForTest")  # Намеренный сбой
    page.click("button[type='submit']")
    expect(page.locator("#flash")).to_contain_text("You logged into a secure area!")

def test_invalid_login(page: Page):
    page.goto("https://the-internet.herokuapp.com/login")
    page.fill("#username", "wronguser")
    page.fill("#password", "wrongpassword")
    page.click("button[type='submit']")
    expect(page.locator("#flash")).to_contain_text("Your username is invalid!")