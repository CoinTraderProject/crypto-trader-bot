import os
import json
import ccxt
import google.generativeai as genai
from dotenv import load_dotenv

def main():
    """
    Gemini API를 사용하여 사용자의 언어를 이해하고 거래 명령을 생성하는 챗봇의 메인 함수
    """
    load_dotenv()
    print("크립토 트레이더 봇을 시작합니다 (Gemini Edition)", flush=True)

    # Gemini API 키 설정
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        print("오류: .env 파일에 GEMINI_API_KEY가 설정되지 않았습니다.", flush=True)
        return
    
    genai.configure(api_key=gemini_api_key)
    print("Gemini API 설정 완료.", flush=True)

    model = genai.GenerativeModel('gemini-1.5-pro')

    # --- ccxt 거래소 객체 생성 (API 키 포함) ---
    upbit_access_key = os.getenv("UPBIT_ACCESS_KEY")
    upbit_secret_key = os.getenv("UPBIT_SECRET_KEY")

    if not upbit_access_key or not upbit_secret_key:
        print("오류: .env 파일에 UPBIT_ACCESS_KEY 또는 UPBIT_SECRET_KEY가 설정되지 않았습니다.", flush=True)
        print("실제 매매를 위해서는 업비트 API 키가 필요합니다.", flush=True)
        return

    try:
        exchange = ccxt.upbit({
            'apiKey': upbit_access_key,
            'secret': upbit_secret_key,
            'options': {
                'createMarketBuyOrderRequiresPrice': False,
            },
        })
        print("ccxt 로 업비트 거래소에 API 키와 함께 연결되었습니다.", flush=True)
    except Exception as e:
        print(f"ccxt 거래소 연결 실패: {e}", flush=True)
        return

    # --- 시스템 프롬프트 업그레이드! ---
    system_prompt = """
    당신은 암호화폐 거래를 돕는 전문 트레이딩 봇입니다. 
    사용자의 자연어 요청을 분석하여, 아래와 같은 JSON 형식의 거래 명령으로 변환해야 합니다.
    - 사용 가능한 action: "buy" (매수), "sell" (매도), "status" (잔고 확인), "price_check" (시세 조회)
    - ticker는 "BTC/KRW", "ETH/KRW"와 같이 "/KRW"를 붙여야 합니다.
    - 사용자가 코인 이름만 말하면 (예: "비트코인"), "BTC/KRW"로 변환해야 합니다.
    - 사용자가 그냥 "잔고" 또는 "얼마 있어?" 라고 물으면 {"action": "status"} 로 응답해야 합니다.
    - 다른 모든 대화에는 {"action": "chat"} 으로 응답하세요.

    예시:
    - 사용자: "비트코인 15000원 어치 사줘" -> {"action": "buy", "ticker": "BTC/KRW", "amount": 15000}
    - 사용자: "이더리움 전량 매도" -> {"action": "sell", "ticker": "ETH/KRW", "amount": "all"}
    - 사용자: "리플 현재가 알려줘" -> {"action": "price_check", "ticker": "XRP/KRW"}
    - 사용자: "안녕?" -> {"action": "chat"}
    """

    print("\n--- 챗봇이 준비되었습니다. 대화를 시작하세요. (종료하려면 'exit' 입력) ---", flush=True)

    while True:
        user_input = input("You: ")
        if user_input.lower() == 'exit':
            print("Bot: 봇을 종료합니다.", flush=True)
            break
        
        print("Bot: 생각 중...", flush=True)

        try:
            full_prompt = system_prompt + "\n사용자: " + user_input
            response = model.generate_content(full_prompt)
            
            bot_response_text = response.text.strip()
            bot_response_text = bot_response_text.encode('utf-8', 'replace').decode('utf-8')

            if bot_response_text.startswith("```json"):
                bot_response_text = bot_response_text[7:-3].strip()

            command_json = json.loads(bot_response_text)
            print(f"Bot: (Gemini 응답: {command_json})", flush=True)

            action = command_json.get('action')

            # --- action에 따라 실제 행동을 구현! ---
            if action == "price_check":
                ticker = command_json.get('ticker')
                if ticker:
                    price = exchange.fetch_ticker(ticker)['last']
                    print(f"Bot: -> {ticker}의 현재 가격은 {price:,.0f} KRW 입니다.", flush=True)
                else:
                    print("Bot: -> 어떤 코인의 가격을 조회할지 모르겠어요.", flush=True)
            elif action == "buy":
                ticker = command_json.get('ticker')
                amount_krw = command_json.get('amount')
                if ticker and amount_krw:
                    print(f"Bot: -> {ticker} {amount_krw}원 매수 주문을 실행합니다...", flush=True)
                    try:
                        # 시장가 매수 (지정가 매수는 create_limit_buy_order 사용)
                        order = exchange.create_market_buy_order(ticker, amount_krw)
                        print(f"Bot: -> 매수 주문 성공! 주문 ID: {order['id']}, 체결 금액: {order['cost']} KRW", flush=True)
                    except ccxt.InsufficientFunds as e:
                        print(f"Bot: -> 매수 실패: 잔고가 부족합니다. (오류: {e})", flush=True)
                    except ccxt.NetworkError as e:
                        print(f"Bot: -> 매수 실패: 네트워크 오류가 발생했습니다. (오류: {e})", flush=True)
                    except ccxt.ExchangeError as e:
                        print(f"Bot: -> 매수 실패: 거래소 오류가 발생했습니다. (오류: {e})", flush=True)
                    except Exception as e:
                        print(f"Bot: -> 매수 실패: 알 수 없는 오류가 발생했습니다. (오류: {e})", flush=True)
                else:
                    print("Bot: -> 어떤 코인을 얼마만큼 매수할지 모르겠어요.", flush=True)
            elif action == "sell":
                print(f"Bot: -> 실행 준비: {command_json.get('ticker')}을(를) {command_json.get('amount')} 만큼 매도합니다.", flush=True)
            elif action == "status":
                print("Bot: -> 실행 준비: 현재 잔고를 조회합니다.", flush=True)
            else: # action == 'chat'
                print("Bot: -> 일반 대화입니다. 거래를 실행하지 않습니다.", flush=True)

        except Exception as e:
            safe_error_message = str(e).encode('utf-8', 'replace').decode('utf-8')
            print(f"Bot: 앗, 오류가 발생했어요. (자세한 오류: {safe_error_message})", flush=True)

if __name__ == "__main__":
    main()

