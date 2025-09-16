# Python 3.9 이미지를 기반으로 합니다.
FROM python:3.9-slim

# 컨테이너 내 작업 디렉토리를 설정합니다.
WORKDIR /usr/src/app

# 'curl'을 설치합니다. (네트워크 진단용)
RUN apt-get update && apt-get install -y curl

# requirements.txt 파일을 복사하고 라이브러리를 설치합니다.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# app 폴더의 모든 코드를 컨테이너의 작업 디렉토리로 복사합니다.
COPY ./app .

# 컨테이너가 시작될 때 실행할 명령어를 정의합니다.
CMD ["python", "main.py"]
