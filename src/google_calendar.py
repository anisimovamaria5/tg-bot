import os
from datetime import datetime, time, timedelta
from typing import List, Tuple, Dict
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2 import service_account
from config import GOOGLE_PRIVATE_KEY, GOOGLE_CLIENT_EMAIL

class GoogleCalendarAPI:
    
    def __init__(self):
        self._service = None
    
    def _get_service_account_info(self):
        """Получение Service Account данных из переменных окружения"""

        private_key = GOOGLE_PRIVATE_KEY
        client_email = GOOGLE_CLIENT_EMAIL
        
        if private_key and client_email:
            return {
                "type": "service_account",
                "project_id": os.getenv('GOOGLE_PROJECT_ID', ''),
                "private_key_id": os.getenv('GOOGLE_PRIVATE_KEY_ID', ''),
                "private_key": private_key.replace('\\n', '\n'),
                "client_email": client_email,
                "client_id": os.getenv('GOOGLE_CLIENT_ID', ''),
                "auth_uri": os.getenv('GOOGLE_AUTH_URI', 'https://accounts.google.com/o/oauth2/auth'),
                "token_uri": os.getenv('GOOGLE_TOKEN_URI', 'https://oauth2.googleapis.com/token'),
                "auth_provider_x509_cert_url": os.getenv('GOOGLE_AUTH_PROVIDER_CERT_URL', 'https://www.googleapis.com/oauth2/v1/certs'),
                "client_x509_cert_url": os.getenv('GOOGLE_CLIENT_CERT_URL', '')
            }
        
        
        raise ValueError(
            "Не найдены данные Service Account. "
            "Для сервера установите GOOGLE_SERVICE_ACCOUNT_JSON переменную."
        )
    
    @property
    def service(self):
        if self._service is None:
            try:
                service_account_info = self._get_service_account_info()
                
                SCOPES = ['https://www.googleapis.com/auth/calendar']
                credentials = service_account.Credentials.from_service_account_info(
                    service_account_info,
                    scopes=SCOPES
                )
                
                self._service = build('calendar', 'v3', credentials=credentials)
                
                print("✅ Google Calendar Service инициализирован")
            except Exception as e:
                print(f"❌ Ошибка инициализации Google Calendar: {e}")
                raise
        
        return self._service
    
    async def create_event(self, calendar_id='primary', **event_data):
        """Создать событие в календаре"""
        try:
            event = self.service.events().insert(
                calendarId=calendar_id,
                body=event_data
            ).execute()
            print(f"✅ Событие создано: {event.get('htmlLink')}")
            return event
        except Exception as e:
            print(f"❌ Ошибка создания события: {e}")
            return {"error": str(e)}
    
    async def get_busy_periods(self, date: datetime.date) -> List[Dict]:
        """Получить занятые периоды на указанную дату"""
        try:

            time_min = datetime(date.year, date.month, date.day, 0, 0, 0).isoformat() + 'Z'
            time_max = datetime(date.year, date.month, date.day, 23, 59, 59).isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            print(f"📅 Найдено событий: {len(events)}")
            return events
            
        except HttpError as error:
            print(f'❌ Ошибка Google Calendar API: {error}')
            return []
    
    async def get_available_slots(self, date: datetime.date) -> List[Tuple[time, time]]:
        """Получить свободные слоты на указанную дату"""
        try:
            events = await self.get_busy_periods(date)
            print(f"📊 Найдено событий в дне: {len(events)}")
            
            slots = []
            
            start_time = datetime.combine(date, time(8, 0))
            end_time = datetime.combine(date, time(20, 0))
            
            busy_periods = []
            for event in events:
                start_str = event.get('start', {}).get('dateTime', event.get('start', {}).get('date'))
                end_str = event.get('end', {}).get('dateTime', event.get('end', {}).get('date'))
                
                if start_str and end_str:
                    try:
                        event_start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
                        event_end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))

                        event_start_local = event_start.replace(tzinfo=None)
                        event_end_local = event_end.replace(tzinfo=None)
                        
                        busy_periods.append((event_start_local, event_end_local))
                        print(f"   🔴 Занято: {event_start_local.time()} - {event_end_local.time()}")
                    except ValueError as e:
                        print(f"⚠️ Ошибка парсинга времени: {e}")
                        continue
            
            print(f"📅 Рабочие часы: {start_time.time()} - {end_time.time()}")

            current = start_time
            while current < end_time:
                slot_end = current + timedelta(hours=1)
                is_available = True
                
                for busy_start, busy_end in busy_periods:
                    if current < busy_end and slot_end > busy_start:
                        is_available = False
                        print(f"   ❌ Слот {current.time()}-{slot_end.time()} пересекается с {busy_start.time()}-{busy_end.time()}")
                        break
                
                if is_available:
                    slots.append((current.time(), slot_end.time()))
                    print(f"   ✅ Свободный слот: {current.time()} - {slot_end.time()}")
                
                current = slot_end
            
            print(f"🎯 Итого свободных слотов: {len(slots)}")
            return slots
            
        except Exception as e:
            print(f"❌ Ошибка в get_available_slots: {e}")
            import traceback
            traceback.print_exc()
            return []
    
calendar_api = GoogleCalendarAPI()    
