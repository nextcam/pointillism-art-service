from flask import Flask, request, send_file, jsonify, render_template_string
from PIL import Image, ImageDraw
import numpy as np
import io
import os
import xml.etree.ElementTree as ET
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Template HTML para a interface
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Conversor Pontilhista</title>
    <meta charset="utf-8">
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .upload-section {
            border: 2px dashed #ccc;
            border-radius: 10px;
            padding: 30px;
            text-align: center;
            margin-bottom: 20px;
        }
        .upload-section:hover {
            border-color: #999;
        }
        input[type="file"] {
            margin: 10px 0;
        }
        .controls {
            display: flex;
            gap: 15px;
            margin: 20px 0;
            flex-wrap: wrap;
        }
        .control-group {
            flex: 1;
            min-width: 200px;
        }
        .mode-section {
            background: #f9f9f9;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            border: 2px solid #e0e0e0;
        }
        .mode-section h3 {
            margin-top: 0;
            color: #333;
        }
        .radio-group {
            margin: 15px 0;
        }
        .radio-group input[type="radio"] {
            margin-right: 8px;
        }
        .radio-group label {
            display: inline;
            font-weight: normal;
            margin-right: 20px;
        }
        .color-picker-group {
            margin: 15px 0;
            display: none;
        }
        .color-picker-group.active {
            display: block;
        }
        input[type="color"] {
            width: 50px;
            height: 40px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #555;
        }
        input[type="range"], select {
            width: 100%;
            padding: 5px;
        }
        button {
            background: #4CAF50;
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin: 10px 5px;
        }
        button:hover {
            background: #45a049;
        }
        .results {
            margin-top: 30px;
            text-align: center;
        }
        .image-comparison {
            display: flex;
            gap: 20px;
            margin-top: 20px;
            flex-wrap: wrap;
        }
        .image-container {
            flex: 1;
            min-width: 300px;
        }
        .image-container img {
            max-width: 100%;
            border-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        }
        .loading {
            display: none;
            text-align: center;
            color: #666;
        }
        .footer {
            text-align: center;
            margin-top: 40px;
            padding: 20px;
            color: #666;
            font-style: italic;
            border-top: 1px solid #eee;
        }
        .footer .heart {
            color: #8A2BE2;
            font-size: 1.2em;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎨 Conversor Pontilhista</h1>
        
        <div class="upload-section">
            <p>Selecione uma imagem para converter em arte pontilhista</p>
            <input type="file" id="imageFile" accept="image/*" />
        </div>
        
        <div class="mode-section">
            <h3>🎨 Modo de Renderização</h3>
            <div class="radio-group">
                <label><input type="radio" name="mode" value="colorful" checked> Colorido (cores originais)</label>
                <label><input type="radio" name="mode" value="monochrome"> Monocromático (cor única)</label>
            </div>
            <div class="color-picker-group" id="colorPickerGroup">
                <label for="dotColor">Cor dos Pontos:</label>
                <input type="color" id="dotColor" value="#000000">
            </div>
        </div>
        
        <div class="controls">
            <div class="control-group">
                <label for="dotSize">Tamanho dos Pontos: <span id="dotSizeValue">8</span></label>
                <input type="range" id="dotSize" min="3" max="20" value="8">
            </div>
            
            <div class="control-group">
                <label for="spacing">Espaçamento: <span id="spacingValue">12</span></label>
                <input type="range" id="spacing" min="5" max="30" value="12">
            </div>
            
            <div class="control-group">
                <label for="contrast">Contraste: <span id="contrastValue">1.2</span></label>
                <input type="range" id="contrast" min="0.5" max="2.0" step="0.1" value="1.2">
            </div>
            
            <div class="control-group">
                <label for="minDotSize">Tamanho Mínimo (fundo): <span id="minDotSizeValue">2</span></label>
                <input type="range" id="minDotSize" min="1" max="8" value="2">
            </div>
        </div>
        
        <div class="controls">
            <div class="control-group">
                <label for="exportFormat">Formato de Exportação:</label>
                <select id="exportFormat">
                    <option value="svg">SVG (Vetorial)</option>
                    <option value="png">PNG (Imagem)</option>
                </select>
            </div>
        </div>
        
        <div style="text-align: center;">
            <button onclick="convertImage()">Converter Imagem</button>
            <button onclick="downloadResult()" id="downloadBtn" style="display: none;">Download Resultado</button>
        </div>
        
        <div class="loading" id="loading">
            <p>Processando imagem... Aguarde...</p>
        </div>
        
        <div class="results" id="results" style="display: none;">
            <div class="image-comparison">
                <div class="image-container">
                    <h3>Imagem Original</h3>
                    <img id="originalImage" />
                </div>
                <div class="image-container">
                    <h3>Imagem Pontilhista</h3>
                    <img id="processedImage" />
                </div>
            </div>
        </div>
    </div>
    
    <div class="footer">
        <span class="heart">💜</span> Feito com carinho para minha pretinha!
    </div>

    <script>
        let currentImageData = null;

        // Atualizar valores dos sliders
        document.getElementById('dotSize').oninput = function() {
            document.getElementById('dotSizeValue').textContent = this.value;
        }
        
        document.getElementById('spacing').oninput = function() {
            document.getElementById('spacingValue').textContent = this.value;
        }
        
        document.getElementById('contrast').oninput = function() {
            document.getElementById('contrastValue').textContent = this.value;
        }
        
        document.getElementById('minDotSize').oninput = function() {
            document.getElementById('minDotSizeValue').textContent = this.value;
        }
        
        // Mostrar/ocultar seletor de cor baseado no modo
        document.querySelectorAll('input[name="mode"]').forEach(radio => {
            radio.addEventListener('change', function() {
                const colorGroup = document.getElementById('colorPickerGroup');
                if (this.value === 'monochrome') {
                    colorGroup.classList.add('active');
                } else {
                    colorGroup.classList.remove('active');
                }
            });
        });

        function convertImage() {
            const fileInput = document.getElementById('imageFile');
            const file = fileInput.files[0];
            
            if (!file) {
                alert('Por favor, selecione uma imagem primeiro!');
                return;
            }

            const formData = new FormData();
            formData.append('image', file);
            formData.append('dot_size', document.getElementById('dotSize').value);
            formData.append('spacing', document.getElementById('spacing').value);
            formData.append('contrast', document.getElementById('contrast').value);
            formData.append('min_dot_size', document.getElementById('minDotSize').value);
            formData.append('export_format', document.getElementById('exportFormat').value);
            
            // Modo e cor
            const mode = document.querySelector('input[name="mode"]:checked').value;
            formData.append('mode', mode);
            if (mode === 'monochrome') {
                formData.append('dot_color', document.getElementById('dotColor').value);
            }

            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').style.display = 'none';

            fetch('/convert', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Erro no servidor');
                }
                const contentType = response.headers.get('content-type');
                const isImage = contentType.includes('image');
                const isSvg = contentType.includes('svg');
                
                return response.blob().then(blob => ({blob, isImage, isSvg}));
            })
            .then(({blob, isImage, isSvg}) => {
                currentImageData = blob;
                const url = URL.createObjectURL(blob);
                
                // Mostrar imagem original
                const originalUrl = URL.createObjectURL(file);
                document.getElementById('originalImage').src = originalUrl;
                
                // Mostrar imagem processada
                if (isImage) {
                    document.getElementById('processedImage').src = url;
                } else if (isSvg) {
                    // Para SVG, inserir diretamente
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const svgContainer = document.getElementById('processedImage').parentNode;
                        svgContainer.innerHTML = '<h3>Imagem Pontilhista</h3>' + e.target.result;
                    };
                    reader.readAsText(blob);
                }
                
                document.getElementById('loading').style.display = 'none';
                document.getElementById('results').style.display = 'block';
                document.getElementById('downloadBtn').style.display = 'inline-block';
            })
            .catch(error => {
                console.error('Erro:', error);
                alert('Erro ao processar imagem: ' + error.message);
                document.getElementById('loading').style.display = 'none';
            });
        }

        function downloadResult() {
            if (currentImageData) {
                const url = URL.createObjectURL(currentImageData);
                const a = document.createElement('a');
                a.href = url;
                
                const format = document.getElementById('exportFormat').value;
                a.download = `imagem_pontilhista.${format}`;
                
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            }
        }
    </script>
</body>
</html>
'''

def hex_to_rgb(hex_color):
    """Converte cor hexadecimal para RGB"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def create_pointillism_effect(image, dot_size=8, spacing=12, contrast=1.2, mode='colorful', dot_color='#000000', min_dot_size=2):
    """
    Cria efeito pontilhista na imagem
    """
    # Converter para RGB se necessário
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Redimensionar se muito grande (para performance)
    max_size = 1200
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    width, height = image.size
    
    # Criar nova imagem com fundo branco
    result = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(result)
    
    # Converter para array numpy para processamento mais rápido
    img_array = np.array(image)
    
    # Aplicar contraste
    img_array = np.clip(img_array * contrast, 0, 255).astype(np.uint8)
    
    # Se modo monocromático, converter cor hex para RGB
    if mode == 'monochrome':
        mono_color = hex_to_rgb(dot_color)
    
    # Desenhar pontos em grade
    for y in range(0, height, spacing):
        for x in range(0, width, spacing):
            if x < width and y < height:
                # Pegar cor do pixel (ou média da região)
                region_x1 = max(0, x - spacing//2)
                region_y1 = max(0, y - spacing//2)
                region_x2 = min(width, x + spacing//2)
                region_y2 = min(height, y + spacing//2)
                
                region = img_array[region_y1:region_y2, region_x1:region_x2]
                avg_color = tuple(np.mean(region.reshape(-1, 3), axis=0).astype(int))
                
                # Calcular intensidade (brilho) para determinar tamanho do ponto
                intensity = sum(avg_color) / (3 * 255)  # 0 a 1
                
                if mode == 'colorful':
                    # Modo colorido: pontos maiores para áreas escuras
                    point_size = int(dot_size * (1.2 - intensity))
                    point_color = avg_color
                else:
                    # Modo monocromático: pontos maiores para áreas escuras, mínimo para fundo
                    if intensity > 0.8:  # Área muito clara (fundo)
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    point_color = mono_color
                
                point_size = max(min_dot_size, min(point_size, dot_size))
                
                # Desenhar ponto circular
                if point_size > 0:
                    x1 = x - point_size // 2
                    y1 = y - point_size // 2
                    x2 = x + point_size // 2
                    y2 = y + point_size // 2
                    
                    draw.ellipse([x1, y1, x2, y2], fill=point_color)
    
    return result

def create_pointillism_svg(image, dot_size=8, spacing=12, contrast=1.2, mode='colorful', dot_color='#000000', min_dot_size=2):
    """
    Cria efeito pontilhista em formato SVG
    """
    # Converter para RGB se necessário
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Redimensionar se muito grande (para performance)
    max_size = 800  # Menor para SVG para não ficar muito pesado
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    width, height = image.size
    
    # Converter para array numpy
    img_array = np.array(image)
    img_array = np.clip(img_array * contrast, 0, 255).astype(np.uint8)
    
    # Criar SVG
    root = ET.Element('svg')
    root.set('xmlns', 'http://www.w3.org/2000/svg')
    root.set('width', str(width))
    root.set('height', str(height))
    root.set('viewBox', f'0 0 {width} {height}')
    
    # Fundo branco
    rect = ET.SubElement(root, 'rect')
    rect.set('width', '100%')
    rect.set('height', '100%')
    rect.set('fill', 'white')
    
    # Desenhar pontos
    for y in range(0, height, spacing):
        for x in range(0, width, spacing):
            if x < width and y < height:
                # Pegar cor da região
                region_x1 = max(0, x - spacing//2)
                region_y1 = max(0, y - spacing//2)
                region_x2 = min(width, x + spacing//2)
                region_y2 = min(height, y + spacing//2)
                
                region = img_array[region_y1:region_y2, region_x1:region_x2]
                avg_color = tuple(np.mean(region.reshape(-1, 3), axis=0).astype(int))
                
                # Calcular intensidade
                intensity = sum(avg_color) / (3 * 255)
                
                if mode == 'colorful':
                    point_size = int(dot_size * (1.2 - intensity))
                    color = f'rgb({avg_color[0]},{avg_color[1]},{avg_color[2]})'
                else:
                    if intensity > 0.8:
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    color = dot_color
                
                point_size = max(min_dot_size, min(point_size, dot_size))
                
                if point_size > 0:
                    circle = ET.SubElement(root, 'circle')
                    circle.set('cx', str(x))
                    circle.set('cy', str(y))
                    circle.set('r', str(point_size // 2))
                    circle.set('fill', color)
    
    # Converter para string
    return ET.tostring(root, encoding='unicode')

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/convert', methods=['POST'])
def convert_image():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'Nenhuma imagem enviada'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'Nenhum arquivo selecionado'}), 400
        
        # Parâmetros
        dot_size = int(request.form.get('dot_size', 8))
        spacing = int(request.form.get('spacing', 12))
        contrast = float(request.form.get('contrast', 1.2))
        min_dot_size = int(request.form.get('min_dot_size', 2))
        mode = request.form.get('mode', 'colorful')
        dot_color = request.form.get('dot_color', '#000000')
        export_format = request.form.get('export_format', 'png')
        
        # Abrir imagem
        image = Image.open(file.stream)
        
        if export_format == 'svg':
            # Gerar SVG
            svg_content = create_pointillism_svg(
                image, dot_size, spacing, contrast, mode, dot_color, min_dot_size
            )
            
            svg_io = io.StringIO(svg_content)
            svg_bytes = io.BytesIO(svg_content.encode('utf-8'))
            
            return send_file(
                svg_bytes, 
                mimetype='image/svg+xml',
                as_attachment=True,
                download_name='imagem_pontilhista.svg'
            )
        else:
            # Gerar PNG
            result_image = create_pointillism_effect(
                image, dot_size, spacing, contrast, mode, dot_color, min_dot_size
            )
            
            img_io = io.BytesIO()
            result_image.save(img_io, 'PNG', quality=95)
            img_io.seek(0)
            
            return send_file(img_io, mimetype='image/png')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health_check():
    return jsonify({'status': 'ok', 'message': 'Serviço funcionando!'})

if __name__ == '__main__':
    print("🎨 Iniciando Serviço de Conversão Pontilhista...")
    print("📍 Acesse: http://localhost:5000")
    print("💜 Feito com carinho para minha pretinha!")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
