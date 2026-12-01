# Código Vermelho - Mensageria com Amazon SQS

Atividade individual da disciplina de Infraestrutura de Software, ADS - CESAR School, 2026.2.

## Sobre o projeto

O Código Vermelho é uma demonstração de mensageria utilizando Amazon SQS, inspirada no projeto Rota Vital, desenvolvido no Projeto Integrador.

A proposta é simular o recebimento de solicitações de hospitais para emissão de guias de transporte de hemocomponentes. Em vez de processar cada solicitação diretamente, o sistema envia as mensagens para uma fila. Os consumidores ficam responsáveis por receber essas mensagens, processar os pedidos e gerar os identificadores das guias.

## Tecnologias utilizadas

- Amazon SQS (fila Standard)
- Python 3
- Boto3
- AWS CLI
- AWS CloudShell

## Estrutura do projeto

```text
codigo-vermelho-mensageria/
├── consumidor.py
├── produtor.py
├── README.md
└── evidencias/
    ├── consumidor1.log
    ├── consumidor2.log
    ├── consumidor1_final.log
    ├── consumidor2_final.log
    └── retorno_visibility_timeout.json
```

## Como funciona

O produtor envia 20 solicitações válidas para a fila `guias` e mais uma mensagem inválida, sem o campo `requisicaoId`.

Cada consumidor recebe uma mensagem por vez. Quando a solicitação é válida, o programa simula o processamento, gera um identificador de guia e exclui a mensagem da fila.

Quando a mensagem não possui o campo obrigatório, o processamento falha. Nesse caso, ela não é excluída e pode ser recebida novamente depois do visibility timeout.

Foram utilizados dois consumidores simultaneamente para observar como o SQS distribui as mensagens.

## Configuração e execução

O projeto foi executado na AWS, utilizando uma fila SQS Standard na região `us-east-1`, com visibility timeout de 15 segundos.

Para reproduzir a execução, é necessário ter uma conta AWS, Python 3, AWS CLI e a biblioteca Boto3.

### 1. Instalação

Instale a biblioteca:

```bash
pip install boto3
```

### 2. Criação da fila

A fila deve ser criada com uma identidade administrativa que tenha permissão para criar filas:

```bash
aws sqs create-queue \
  --queue-name guias \
  --attributes VisibilityTimeout=15
```

### 3. Configuração do usuário IAM

Foi criado um usuário IAM chamado `mensageria-codigo-vermelho`, com uma política de acesso restrita à fila `guias`.

As credenciais foram configuradas em um perfil chamado `mensageria`:

```bash
aws configure --profile mensageria
```

Na configuração, utilize a região `us-east-1` e o formato de saída `json`.

As chaves de acesso não ficam armazenadas nos arquivos Python.

### 4. Envio das mensagens

Para executar o produtor:

```bash
python3 produtor.py
```

O programa envia 21 mensagens para a fila: 20 válidas e uma inválida.

### 5. Execução dos consumidores

Em um terminal, execute:

```bash
python3 -u consumidor.py
```

Em outro terminal, execute o mesmo comando:

```bash
python3 -u consumidor.py
```

Dessa forma, os dois consumidores trabalham simultaneamente, recebendo e processando as mensagens disponíveis na fila.

## Resultados dos testes

No teste final, o produtor enviou 21 mensagens. Os dois consumidores processaram as 20 solicitações válidas.

A divisão ficou da seguinte forma:

- Consumidor 403: 13 mensagens processadas.
- Consumidor 404: 7 mensagens processadas.

A ordem de processamento não foi mantida. Isso é esperado em uma fila Standard, que oferece ordenação de melhor esforço, mas não garante que as mensagens sejam entregues na mesma ordem em que foram enviadas.

A mensagem inválida não foi excluída. Nos registros, foi possível observar várias tentativas de processamento, pois ela não possuía o campo `requisicaoId`.

Depois de encerrar os consumidores e aguardar o visibility timeout, a consulta à fila apresentou os seguintes resultados:

| Atributo | Resultado |
|---|---:|
| Mensagens disponíveis | 1 |
| Mensagens invisíveis | 0 |
| Visibility timeout | 15 segundos |

Os registros dos testes estão disponíveis na pasta `evidencias`.

## Respostas às questões

### 1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?

A mensagem só deve ser apagada depois que o processamento terminar com sucesso. Assim, se acontecer algum erro durante o processamento, ela continua na fila e pode ser recebida novamente.

Se o consumidor apagasse a mensagem antes de processá-la e depois ocorresse uma falha, o pedido seria perdido, pois não estaria mais disponível na fila.

### 2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?

No teste final, o consumidor 403 processou 13 mensagens e o consumidor 404 processou 7. Os dois trabalharam ao mesmo tempo, recebendo mensagens diferentes.

A ordem não foi mantida. Isso acontece porque a fila Standard prioriza a distribuição e a escalabilidade. Esse tipo de fila oferece ordenação de melhor esforço, mas não garante que as mensagens sejam entregues na mesma ordem em que foram enviadas.

### 3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como vocês o tornariam idempotente?

Isso exige que o consumidor esteja preparado para receber uma mensagem repetida sem executar a mesma operação mais de uma vez.

Uma forma de tornar o processamento idempotente seria utilizar o `requisicaoId` como identificador único da solicitação e registrar os pedidos já processados em uma base persistente, como o DynamoDB. Antes de gerar uma nova guia, o consumidor verificaria se aquela solicitação já foi concluída. Uma gravação condicional poderia impedir o processamento duplicado.

### 4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?

O visibility timeout é o período em que uma mensagem fica temporariamente invisível depois que um consumidor a recebe. Isso evita que outros consumidores tentem processá-la ao mesmo tempo.

Neste projeto, o timeout foi configurado para 15 segundos. Como a mensagem inválida não possuía o campo `requisicaoId`, o processamento falhou e ela não foi excluída. Depois do período de invisibilidade, voltou a aparecer na fila e foi recebida novamente.

Uma DLQ (Dead-Letter Queue) é uma fila separada para receber mensagens que falharam repetidamente. Ela evita que mensagens com problemas continuem voltando indefinidamente para a fila principal e permite analisar os erros depois. Neste projeto, a DLQ foi abordada na parte conceitual, mas não foi implementada.

### 5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?

No modelo síncrono, o hospital faz a solicitação e aguarda a resposta da emissão da guia. É um fluxo mais direto e permite saber imediatamente se a operação foi concluída, mas o hospital fica dependente da disponibilidade e do tempo de resposta do serviço.

No modelo assíncrono, o hospital envia a solicitação para uma fila e pode continuar suas atividades sem esperar pelo processamento. Um consumidor fica responsável por emitir a guia posteriormente.

Com a fila, o sistema ganha mais flexibilidade, desacoplamento e capacidade de lidar com picos de solicitações. Por outro lado, a resposta não é imediata e é necessário acompanhar o processamento, tratar falhas e evitar duplicidade de operações.

## Uso de inteligência artificial

Foi utilizado o ChatGPT como apoio durante o desenvolvimento, principalmente para esclarecer conceitos de Amazon SQS, orientar a configuração da AWS, revisar o código Python e ajudar na organização das respostas e da documentação.

As configurações, os comandos e o funcionamento do produtor e dos consumidores foram testados no AWS CloudShell. Os resultados apresentados neste README foram baseados nas execuções realizadas no ambiente AWS.
