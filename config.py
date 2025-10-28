"""
설정 파일
"""

# 한국투자증권 API URL
BASE_URL = "https://openapi.koreainvestment.com:9443"  # 실전투자
# BASE_URL = "https://openapivts.koreainvestment.com:29443"  # 모의투자 (테스트용)

# 삼성전자 종목코드
SAMSUNG_CODE = "005930"

# 매매 설정
BUY_RATIO = 0.95  # 매수 시 사용할 예수금 비율 (95%)
CHECK_INTERVAL = 60  # 체크 주기 (초) - 기본 60초
MA_PERIOD = 20  # 이동평균 기간 (일)
