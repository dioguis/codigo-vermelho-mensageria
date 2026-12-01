import json
import boto3

session = boto3.Session(profile_name="mensageria")
sqs = session.client("sqs", region_name="us-east-1")

url = sqs.get_queue_url(QueueName="guias")["QueueUrl"]

for i in range(1, 21):
    pedido = {
        "requisicaoId": f"R-{i:03d}",
        "hospital": "Hospital Português"
    }

    sqs.send_message(
        QueueUrl=url,
        MessageBody=json.dumps(pedido)
    )

# Mensagem inválida, sem requisicaoId
pedido_invalido = {
    "hospital": "Hospital Português"
}

sqs.send_message(
    QueueUrl=url,
    MessageBody=json.dumps(pedido_invalido)
)

print("21 mensagens enviadas para a fila guias.")
