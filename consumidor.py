import json
import os
import time
import boto3

session = boto3.Session(profile_name="mensageria")
sqs = session.client("sqs", region_name="us-east-1")
url = sqs.get_queue_url(QueueName="guias")["QueueUrl"]

def processar(pedido):
    if "requisicaoId" not in pedido:
        raise ValueError("Mensagem sem requisicaoId")

    guia = "G-" + pedido["requisicaoId"]

    print(
        f"Consumidor {os.getpid()} | "
        f"Guia {guia} | "
        f"Hospital: {pedido.get('hospital')}",
        flush=True
    )

while True:
    resposta = sqs.receive_message(
        QueueUrl=url,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=10,
        AttributeNames=["ApproximateReceiveCount"]
    )

    for mensagem in resposta.get("Messages", []):
        try:
            pedido = json.loads(mensagem["Body"])

            processar(pedido)

            time.sleep(1)

            sqs.delete_message(
                QueueUrl=url,
                ReceiptHandle=mensagem["ReceiptHandle"]
            )

            print("Mensagem processada e excluída.", flush=True)

        except Exception as erro:
            tentativas = mensagem.get("Attributes", {}).get(
                "ApproximateReceiveCount", "?"
            )
            print(
                f"Falha no processamento: {erro}. "
                f"Tentativa: {tentativas}. Mensagem mantida na fila.",
                flush=True
            )
