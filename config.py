from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://postgres:pass@localhost:5432/ad-mails"
    
    # Mail Settings (Resend API)
    RESEND_API_KEY: str = "re_UasDaCZt_9zoboDHRHzZwCPvVguubUKAS"
    MAIL_FROM: str = "Choisir Craft <noreply@choisircraft.com>"# Change this to your verified domain e.g. info@adconcepts.in
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
