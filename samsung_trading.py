#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
삼성전자 20일 이평선 자동매매 스크립트
한국투자증권 API 사용
"""

import requests
import json
import time
import datetime
from config import *
import pandas as pd
from dotenv import load_dotenv
import os

# 환경변수 로드
load_dotenv()

class KISTrader:
    """한국투자증권 API 트레이딩 클래스"""

    def __init__(self):
        self.APP_KEY = os.getenv('APP_KEY')
        self.APP_SECRET = os.getenv('APP_SECRET')
        self.ACC_NO = os.getenv('ACCOUNT_NUMBER')
        self.CANO = self.ACC_NO.split('-')[0]  # 계좌번호 앞자리
        self.ACNT_PRDT_CD = self.ACC_NO.split('-')[1]  # 계좌번호 뒷자리
        self.BASE_URL = BASE_URL
        self.access_token = None
        self.token_expired = None

    def get_access_token(self):
        """접근 토큰 발급"""
        url = f"{self.BASE_URL}/oauth2/tokenP"
        headers = {"content-type": "application/json"}
        data = {
            "grant_type": "client_credentials",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET
        }

        try:
            res = requests.post(url, headers=headers, data=json.dumps(data))
            if res.status_code == 200:
                token_data = res.json()
                self.access_token = token_data['access_token']
                self.token_expired = datetime.datetime.now() + datetime.timedelta(seconds=token_data['expires_in'])
                print(f"✓ 토큰 발급 성공 (만료: {self.token_expired})")
                return True
            else:
                print(f"✗ 토큰 발급 실패: {res.text}")
                return False
        except Exception as e:
            print(f"✗ 토큰 발급 오류: {e}")
            return False

    def check_token(self):
        """토큰 유효성 확인 및 갱신"""
        if not self.access_token or datetime.datetime.now() >= self.token_expired:
            return self.get_access_token()
        return True

    def get_current_price(self, stock_code):
        """현재가 조회"""
        if not self.check_token():
            return None

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-price"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "FHKST01010100"
        }
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code
        }

        try:
            res = requests.get(url, headers=headers, params=params)
            if res.status_code == 200:
                data = res.json()
                if data['rt_cd'] == '0':
                    return int(data['output']['stck_prpr'])
            print(f"✗ 현재가 조회 실패: {res.text}")
            return None
        except Exception as e:
            print(f"✗ 현재가 조회 오류: {e}")
            return None

    def get_daily_price(self, stock_code, days=30):
        """일별 주가 데이터 조회"""
        if not self.check_token():
            return None

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/quotations/inquire-daily-price"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "FHKST01010400"
        }

        end_date = datetime.datetime.now().strftime("%Y%m%d")

        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": stock_code,
            "FID_PERIOD_DIV_CODE": "D",
            "FID_ORG_ADJ_PRC": "0",
            "FID_INPUT_DATE_1": "",
            "FID_INPUT_DATE_2": end_date
        }

        try:
            res = requests.get(url, headers=headers, params=params)
            if res.status_code == 200:
                data = res.json()
                if data['rt_cd'] == '0':
                    df = pd.DataFrame(data['output'])
                    df = df[['stck_bsop_date', 'stck_clpr']]
                    df.columns = ['date', 'close']
                    df['close'] = df['close'].astype(int)
                    df = df.sort_values('date')
                    return df.head(days)
            print(f"✗ 일별 데이터 조회 실패: {res.text}")
            return None
        except Exception as e:
            print(f"✗ 일별 데이터 조회 오류: {e}")
            return None

    def calculate_ma(self, stock_code, period=20):
        """이동평균 계산"""
        df = self.get_daily_price(stock_code, days=period+5)
        if df is not None and len(df) >= period:
            ma = df['close'].tail(period).mean()
            print(f"✓ {period}일 이평선: {ma:.2f}원")
            return ma
        return None

    def get_balance(self, stock_code):
        """보유 주식 수량 조회"""
        if not self.check_token():
            return 0

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/trading/inquire-balance"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "TTTC8434R"
        }
        params = {
            "CANO": self.CANO,
            "ACNT_PRDT_CD": self.ACNT_PRDT_CD,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": ""
        }

        try:
            res = requests.get(url, headers=headers, params=params)
            if res.status_code == 200:
                data = res.json()
                if data['rt_cd'] == '0':
                    stocks = data['output1']
                    for stock in stocks:
                        if stock['pdno'] == stock_code:
                            quantity = int(stock['hldg_qty'])
                            print(f"✓ 보유수량: {quantity}주")
                            return quantity
            return 0
        except Exception as e:
            print(f"✗ 잔고 조회 오류: {e}")
            return 0

    def get_cash_balance(self):
        """예수금 조회"""
        if not self.check_token():
            return 0

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/trading/inquire-psbl-order"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "TTTC8908R"
        }
        params = {
            "CANO": self.CANO,
            "ACNT_PRDT_CD": self.ACNT_PRDT_CD,
            "PDNO": SAMSUNG_CODE,
            "ORD_UNPR": "0",
            "ORD_DVSN": "01",
            "CMA_EVLU_AMT_ICLD_YN": "Y",
            "OVRS_ICLD_YN": "Y"
        }

        try:
            res = requests.get(url, headers=headers, params=params)
            if res.status_code == 200:
                data = res.json()
                if data['rt_cd'] == '0':
                    cash = int(data['output']['ord_psbl_cash'])
                    print(f"✓ 주문가능현금: {cash:,}원")
                    return cash
            return 0
        except Exception as e:
            print(f"✗ 예수금 조회 오류: {e}")
            return 0

    def buy_stock(self, stock_code, quantity):
        """주식 시장가 매수"""
        if not self.check_token():
            return False

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/trading/order-cash"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "TTTC0802U"
        }
        data = {
            "CANO": self.CANO,
            "ACNT_PRDT_CD": self.ACNT_PRDT_CD,
            "PDNO": stock_code,
            "ORD_DVSN": "01",  # 01: 시장가
            "ORD_QTY": str(quantity),
            "ORD_UNPR": "0"
        }

        try:
            res = requests.post(url, headers=headers, data=json.dumps(data))
            if res.status_code == 200:
                result = res.json()
                if result['rt_cd'] == '0':
                    print(f"✓ 매수 주문 성공: {quantity}주")
                    return True
            print(f"✗ 매수 주문 실패: {res.text}")
            return False
        except Exception as e:
            print(f"✗ 매수 주문 오류: {e}")
            return False

    def sell_stock(self, stock_code, quantity):
        """주식 시장가 매도"""
        if not self.check_token():
            return False

        url = f"{self.BASE_URL}/uapi/domestic-stock/v1/trading/order-cash"
        headers = {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.APP_KEY,
            "appsecret": self.APP_SECRET,
            "tr_id": "TTTC0801U"
        }
        data = {
            "CANO": self.CANO,
            "ACNT_PRDT_CD": self.ACNT_PRDT_CD,
            "PDNO": stock_code,
            "ORD_DVSN": "01",  # 01: 시장가
            "ORD_QTY": str(quantity),
            "ORD_UNPR": "0"
        }

        try:
            res = requests.post(url, headers=headers, data=json.dumps(data))
            if res.status_code == 200:
                result = res.json()
                if result['rt_cd'] == '0':
                    print(f"✓ 매도 주문 성공: {quantity}주")
                    return True
            print(f"✗ 매도 주문 실패: {res.text}")
            return False
        except Exception as e:
            print(f"✗ 매도 주문 오류: {e}")
            return False


class TradingStrategy:
    """20일 이평선 매매 전략"""

    def __init__(self, trader):
        self.trader = trader
        self.prev_position = None  # 이전 포지션 (MA 위/아래)

    def check_signal(self, stock_code):
        """매매 신호 확인"""
        current_price = self.trader.get_current_price(stock_code)
        ma_20 = self.trader.calculate_ma(stock_code, 20)

        if current_price is None or ma_20 is None:
            return None

        print(f"\n현재가: {current_price:,}원 | 20일 이평선: {ma_20:,.2f}원")

        # 현재 포지션 판단
        current_position = "above" if current_price > ma_20 else "below"

        signal = None

        # 골든크로스: 이평선 아래 -> 위로 돌파 (매수 신호)
        if self.prev_position == "below" and current_position == "above":
            signal = "BUY"
            print("📈 골든크로스 발생! 매수 신호")

        # 데드크로스: 이평선 위 -> 아래로 돌파 (매도 신호)
        elif self.prev_position == "above" and current_position == "below":
            signal = "SELL"
            print("📉 데드크로스 발생! 매도 신호")

        else:
            print(f"⏸️  신호 없음 (현재 이평선 {current_position})")

        self.prev_position = current_position

        return signal

    def execute_trade(self, stock_code):
        """매매 실행"""
        signal = self.check_signal(stock_code)

        if signal == "BUY":
            # 이미 보유 중인지 확인
            holding = self.trader.get_balance(stock_code)
            if holding > 0:
                print(f"ℹ️  이미 {holding}주 보유 중입니다. 매수하지 않습니다.")
                return

            # 매수 가능 금액 확인
            cash = self.trader.get_cash_balance()
            current_price = self.trader.get_current_price(stock_code)

            if cash > 0 and current_price:
                # 가용 현금의 95% 사용 (수수료 고려)
                buy_amount = int(cash * BUY_RATIO)
                quantity = buy_amount // current_price

                if quantity > 0:
                    print(f"💰 매수 실행: {quantity}주 (예상금액: {quantity * current_price:,}원)")
                    self.trader.buy_stock(stock_code, quantity)
                else:
                    print("⚠️  매수 가능 수량 부족")

        elif signal == "SELL":
            # 보유 수량 확인
            holding = self.trader.get_balance(stock_code)
            if holding > 0:
                print(f"💸 매도 실행: {holding}주")
                self.trader.sell_stock(stock_code, holding)
            else:
                print("ℹ️  보유 주식이 없습니다.")


def is_market_open():
    """장 운영 시간 확인 (평일 09:00-15:30)"""
    now = datetime.datetime.now()

    # 주말 체크
    if now.weekday() >= 5:
        return False

    # 시간 체크 (09:00 ~ 15:30)
    market_start = now.replace(hour=9, minute=0, second=0, microsecond=0)
    market_end = now.replace(hour=15, minute=30, second=0, microsecond=0)

    return market_start <= now <= market_end


def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("삼성전자 20일 이평선 자동매매 시스템")
    print("=" * 60)

    # 트레이더 및 전략 초기화
    trader = KISTrader()
    strategy = TradingStrategy(trader)

    # 초기 토큰 발급
    if not trader.get_access_token():
        print("✗ 인증 실패. 프로그램을 종료합니다.")
        return

    print(f"\n모니터링 종목: 삼성전자 ({SAMSUNG_CODE})")
    print(f"체크 주기: {CHECK_INTERVAL}초")
    print(f"매수 비율: {BUY_RATIO*100}%\n")

    # 초기 포지션 설정
    current_price = trader.get_current_price(SAMSUNG_CODE)
    ma_20 = trader.calculate_ma(SAMSUNG_CODE, 20)
    if current_price and ma_20:
        strategy.prev_position = "above" if current_price > ma_20 else "below"
        print(f"초기 포지션: {strategy.prev_position}\n")

    # 메인 루프
    while True:
        try:
            current_time = datetime.datetime.now()
            print(f"\n[{current_time.strftime('%Y-%m-%d %H:%M:%S')}]")

            if is_market_open():
                print("🔔 장 운영 중 - 매매 신호 체크")
                strategy.execute_trade(SAMSUNG_CODE)
            else:
                print("🔕 장 마감 시간 - 대기 중...")

            print(f"다음 체크까지 {CHECK_INTERVAL}초 대기...\n")
            time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            print("\n\n프로그램을 종료합니다.")
            break
        except Exception as e:
            print(f"\n✗ 오류 발생: {e}")
            print(f"{CHECK_INTERVAL}초 후 재시도...\n")
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
