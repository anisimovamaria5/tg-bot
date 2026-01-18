from google_calendar import GoogleCalendarAPI

google_calendar_instance = GoogleCalendarAPI()

def get_google_calendar() -> GoogleCalendarAPI:
    return google_calendar_instance