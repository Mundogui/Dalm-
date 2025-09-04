from flask import Flask, request, url_for, redirect, send_from_directory
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from flask import render_template
import base64
from io import BytesIO


# Inicialize o aplicativo Flask
app = Flask(__name__)

# Conectar ao banco de dados (isso criará um novo arquivo de banco de dados se não existir)
conn = sqlite3.connect('respostas.db')
cursor = conn.cursor()

# Criar a tabela para armazenar as respostas
cursor.execute('''
    CREATE TABLE IF NOT EXISTS respostas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email VARCHAR,
        tempo VARCHAR,
        setor VARCHAR,
        tipo_usuario VARCHAR,
        estrategia1 INTEGER,
        estrategia2 INTEGER,
        estrategia3 INTEGER,
        estrategia4 INTEGER,
        estrategia5 INTEGER,
        processo1 INTEGER,
        processo2 INTEGER,
        processo3 INTEGER,
        processo4 INTEGER,
        processo5 INTEGER

    )
''')

# Salvar as alterações e fechar a conexão
conn.commit()
conn.close()

def determine_level(sum_y, sum_x):
    """
    Determina o nível da organização com base nas coordenadas.
    """
    if 0 <= sum_y <= 20 and 0 <= sum_x <= 20:
        return 'Baixa Intenção'
    elif 0 <= sum_y <= 20 and 21 <= sum_x <= 40:
        return 'Embrionário'
    elif 21 <= sum_y <= 40 and 0 <= sum_x <= 20:
        return 'Inclusão'
    elif 21 <= sum_y <= 40 and 21 <= sum_x <= 40:
        return 'Maturidade de Adoção'

def generate_plot(sum_y, sum_x):
    """
    Gera um gráfico cartesiano e retorna a imagem codificada em base64.
    """
    plt.plot([0, 40], [20, 20], 'k--', linewidth=1)  # Linha horizontal
    plt.plot([20, 20], [0, 40], 'k--', linewidth=1)  # Linha vertical
    plt.scatter(sum_x, sum_y, color='red', marker='o')
    plt.title('Matriz 2x2 DALM')
    plt.xlim(0, 40)
    plt.ylim(0, 40)
    plt.xlabel('D1 (Sócio Institucional)')
    plt.ylabel('D2 (Recursos & Tecnologia)')
    plt.grid(True)

    # Converter o gráfico em base64
    image_stream = BytesIO()
    plt.savefig(image_stream, format='png')
    plt.close()

    # Codificar em base64 e retornar como string
    encoded_image = base64.b64encode(image_stream.getvalue()).decode('utf-8')

    return encoded_image

def fetch_data_from_database():
    conn = sqlite3.connect('respostas.db')
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM respostas')
    responses = cursor.fetchall()

    conn.close()

    return responses

def calculate_frequencies(responses):
    # Inicialize uma lista de frequências para cada categoria de resposta
    frequencies = [[0] * 11 for _ in range(10)]   #verificar

    # Intere sobre as respostas e conte as frequências
    for response in responses:
        for i in range(10):
            answer = response[i + 5]  # As respostas começam no índice 5 da tupla
            frequencies[i][answer] += 1

    return frequencies


# Rota para a página principal (index.html)
@app.route('/')
def index():
    return render_template('index.html')

# Rota para a página admin (admin.html)
@app.route('/admin')
def admin():
    return render_template('admin.html')

# Rota para o arquivo CSS
@app.route('/static/css/style.css')
def style():
    return send_from_directory('static/css', 'style.css')

# Rota para o arquivo JavaScript
@app.route('/static/js/script.js')
def script():
    return send_from_directory('static/js', 'script.js')

# Rota para o Grafico de Distribuição
@app.route('/distribution_chart', methods=['GET'])
def distribution_chart():
    responses = fetch_data_from_database()
    frequencies = calculate_frequencies(responses)

    # Certifique-se de que frequencies seja uma lista bidimensional
    assert all(isinstance(row, list) for row in frequencies), "Frequencies should be a 2D list"

    category_names = ['0', '1', '2', '3', '4']
    labels = [
            'INS', 'GST', 'DOC', 'DIS', 'INV',
            'CMA', 'UMA', 'TED', 'OSK', 'CSK'
        ]

    # Converta frequencies para um array numpy
    data = np.array(frequencies)

    data_cum = data.cumsum(axis=1)
    category_colors = plt.cm.get_cmap('RdYlGn', len(category_names))(range(len(category_names)))
    # category_colors = plt.colormaps['RdYlGn'](np.linspace(0.15, 0.85, data.shape[1]))

    fig, ax = plt.subplots(figsize=(9.2, 5))
    ax.invert_yaxis()
    ax.xaxis.set_visible(False)
    ax.set_xlim(0, np.max(np.sum(data, axis=1)))

    for i, (colname, color) in enumerate(zip(category_names, category_colors)):
        widths = data[:, i]
        starts = data_cum[:, i] - widths
        rects = ax.barh(labels, widths, left=starts, height=0.5,
                        label=colname, color=color)

        r, g, b, _ = color
        text_color = 'white' if r * g * b < 0.5 else 'darkgrey'
        ax.bar_label(rects, label_type='center', color=text_color)

    # Adicione a legenda diretamente ao gráfico usando ax.legend
    ax.legend(title='Legenda', bbox_to_anchor=(1, 1), loc='upper left')


    # Converta a imagem para base64
    image_stream = BytesIO()
    plt.savefig(image_stream, format='png')
    plt.close()
    encoded_image = base64.b64encode(image_stream.getvalue()).decode('utf-8')

    # Renderizar a página com o gráfico incorporado
    return render_template('distribution_chart_embedded.html', encoded_image=encoded_image)


# Página com o formulário de questionário
@app.route('/questionario', methods=['GET', 'POST'])
def questionario():
    if request.method == 'POST':
        if request.form.get('generate_all'):
            return redirect(url_for('generate_all_graph'))
        else:
            # Lógica para calcular as somas e determinar o nível da organização vai aqui
            # ...

            # Obtenha os dados do formulário
            email = request.form.get('email')
            tempo = request.form.get('tempo')
            setor = request.form.get('setor')
            tipo_usuario = request.form.get('tipo_usuario')

            # Obtenha as respostas do formulário
            estrategia = [int(request.form[f'estrategia{i}']) for i in range(1, 6)]
            processo = [int(request.form[f'processo{i}']) for i in range(1, 6)]

            # Conectar ao banco de dados
            conn = sqlite3.connect('respostas.db')
            cursor = conn.cursor()

            # Inserir os dados na tabela respostas
            cursor.execute('''
                INSERT INTO respostas (
                    email, tempo, setor, tipo_usuario,
                    estrategia1, estrategia2, estrategia3, estrategia4, estrategia5,
                    processo1, processo2, processo3, processo4, processo5
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (email, tempo, setor, tipo_usuario, *estrategia, *processo))

            # Salvar as alterações
            conn.commit()

            # Fechar a conexão
            conn.close()

            # Calcule as somas para os eixos x e y
            sum_estrategia = sum(estrategia)
            sum_processo = sum(processo)

            sum_y = sum_estrategia * 2
            sum_x = sum_processo * 2
            level = determine_level(sum_y, sum_x)
            plot_image = generate_plot(sum_y, sum_x)

            # Redireciona para a página específica de acordo com o nível
            if level == 'Baixa Intenção':
                return render_template('inicial.html', level=level, plot_image=plot_image)
            elif level == 'Embrionário':
                return render_template('gerenciado.html', level=level, plot_image=plot_image)
            elif level == 'Inclusão':
                return render_template('definido.html', level=level, plot_image=plot_image)
            elif level == 'Maturidade de Adoção':
                return render_template('integrado.html', level=level, plot_image=plot_image)

    # Se for um pedido GET, renderize o formulário
    return render_template('questionario.html')

# Rota para o link externo
@app.route('/external_link', methods=['GET', 'POST'])
def external_link():
    # Substitua 'SEU_LINK_EXTERN0' pelo link desejado
    external_file_path = 'inicial.pdf'  # Caminho relativo ao diretório 'static'
    return redirect(url_for('static', filename=external_file_path, _external=True))

# Rota para o link externo Gerenciado
@app.route('/external_link2', methods=['GET', 'POST'])
def external_link2():
    # Substitua 'SEU_LINK_EXTERN0' pelo link desejado
    external_file_path = 'gerenciado.pdf'  # Caminho relativo ao diretório 'static'
    return redirect(url_for('static', filename=external_file_path, _external=True))

# Rota para o link externo Gerenciado
@app.route('/external_link3', methods=['GET', 'POST'])
def external_link3():
    # Substitua 'SEU_LINK_EXTERN0' pelo link desejado
    external_file_path = 'definido.pdf'  # Caminho relativo ao diretório 'static'
    return redirect(url_for('static', filename=external_file_path, _external=True))

# Rota para o link externo Gerenciado
@app.route('/external_link4', methods=['GET', 'POST'])
def external_link4():
    # Substitua 'SEU_LINK_EXTERN0' pelo link desejado
    external_file_path = 'integrado.pdf'  # Caminho relativo ao diretório 'static'
    return redirect(url_for('static', filename=external_file_path, _external=True))

# Rota para gerar o gráfico com todas as respostas
@app.route('/generate_all_graph', methods=['GET'])
def generate_all_graph():
    # Conectar ao banco de dados
    conn = sqlite3.connect('respostas.db')
    cursor = conn.cursor()

    # Obter todas as respostas do banco de dados
    cursor.execute('SELECT * FROM respostas')
    all_responses = cursor.fetchall()

    # Fechar a conexão
    conn.close()

    # Inicializar listas para armazenar as coordenadas dos pontos
    sum_y_values = []
    sum_x_values = []

    # Processar as respostas e calcular as coordenadas
    for response in all_responses:
        sum_estrategia = sum(response[5:10])
        sum_processo = sum(response[10:15])

        # Calcule as somas corretamente para os eixos x e y
        sum_y = sum_estrategia * 2  # Estratégia vai para o eixo Y
        sum_x = sum_processo * 2 # Processo vai para o eixo X

        # Imprima as coordenadas do ponto de interseção
        print(sum_y, sum_x)

        sum_y_values.append(sum_y)
        sum_x_values.append(sum_x)

    # Gere o gráfico
    plt.plot([0, 40], [20, 20], 'k--', linewidth=1)  # Linha horizontal
    plt.plot([20, 20], [0, 40], 'k--', linewidth=1)  # Linha vertical
    plt.scatter(sum_x_values, sum_y_values, color='blue', marker='o')

    plt.title('Matriz DALM - Todas as Respostas')
    plt.xlim(0, 40)
    plt.ylim(0, 40)
    plt.xlabel('Recursos Tecnologia')
    plt.ylabel('Sócio Institucional')
    plt.grid(True)

    # Converter o gráfico em base64
    image_stream = BytesIO()
    plt.savefig(image_stream, format='png')
    plt.close()

    # Codificar em base64 e retornar como string
    encoded_image = base64.b64encode(image_stream.getvalue()).decode('utf-8')

    # Renderizar a página de resultado com o gráfico
    return render_template('result_total.html', plot_image=encoded_image)


# Rota para criar o box plot
@app.route('/box_plot', methods=['GET'])
def box_plot():
    # Conectar ao banco de dados
    conn = sqlite3.connect('respostas.db')
    cursor = conn.cursor()

    # Obter as respostas (estratégia1 a processo5) do banco de dados
    cursor.execute('SELECT estrategia1, estrategia2, estrategia3, estrategia4, estrategia5, processo1, processo2, processo3, processo4, processo5 FROM respostas')
    respostas = cursor.fetchall()

    # Fechar a conexão com o banco de dados
    conn.close()

    # Transformar as respostas em um array numpy para manipulação
    data = np.array(respostas)

    # Criar o box plot usando Matplotlib
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.boxplot(data, patch_artist=True)

    # Configurações estéticas do gráfico
    ax.set_title('Distribuição das Pontuações por Variável', fontsize=16)
    ax.set_xlabel('Variáveis', fontsize=12)
    ax.set_ylabel('Pontuação', fontsize=12)
    ax.set_xticklabels([
        'INS', 'GST', 'DOC', 'DIS', 'INV',
        'CMA', 'UMA', 'TED', 'OSK', 'CSK'
    ])

    # Converter o gráfico para base64
    image_stream = BytesIO()
    plt.savefig(image_stream, format='png')
    plt.close()

    encoded_image = base64.b64encode(image_stream.getvalue()).decode('utf-8')

    # Renderizar o template com o gráfico incorporado
    return render_template('box_plot.html', plot_image=encoded_image)

@app.route('/radar_chart/<setor>')
def radar_chart(setor):
    # Código para gerar o gráfico de radar baseado no setor
    return render_template('radar_chart.html', setor=setor)

# Execute o aplicativo
if __name__ == '__main__':
    app.run(debug=True)