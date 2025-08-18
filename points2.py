from flask import Flask, request, send_file, jsonify, render_template_string
from PIL import Image, ImageDraw, ImageEnhance
import numpy as np
import io
import os
import xml.etree.ElementTree as ET
from werkzeug.utils import secure_filename
import math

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
            max-width: 900px;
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
            padding: 40px;
            text-align: center;
            margin-bottom: 20px;
            transition: all 0.3s ease;
            position: relative;
            min-height: 120px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            cursor: pointer;
        }
        .upload-section.drag-over {
            border-color: #4CAF50;
            background-color: #f0f8f0;
            transform: scale(1.02);
        }
        .upload-section.has-image {
            border-color: #4CAF50;
            background-color: #f9fff9;
        }
        .upload-icon {
            font-size: 48px;
            color: #ccc;
            margin-bottom: 10px;
            pointer-events: none;
        }
        .upload-section.has-image .upload-icon {
            color: #4CAF50;
        }
        .upload-text {
            font-size: 16px;
            color: #666;
            margin-bottom: 15px;
            pointer-events: none;
        }
        .upload-section.has-image .upload-text {
            color: #4CAF50;
            font-weight: bold;
        }
        #imageFile {
            position: absolute;
            opacity: 0;
            width: 100%;
            height: 100%;
            cursor: pointer;
        }
        .image-preview {
            max-width: 200px;
            max-height: 150px;
            margin-top: 15px;
            border-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            display: none;
            pointer-events: none;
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
            cursor: pointer;
        }
        .color-picker-group, .gradient-group {
            margin: 15px 0;
            display: none;
        }
        .color-picker-group.active, .gradient-group.active {
            display: block;
        }
        .color-options {
            display: flex;
            gap: 20px;
            margin: 15px 0;
            flex-wrap: wrap;
        }
        .color-option {
            flex: 1;
            min-width: 140px;
        }
        .gradient-colors {
            display: flex;
            gap: 15px;
            margin: 10px 0;
            align-items: center;
        }
        .gradient-colors > div {
            flex: 1;
        }
        .gradient-direction {
            margin: 15px 0;
        }
        .gradient-direction select {
            width: 100%;
            padding: 8px;
        }
        input[type="color"] {
            width: 60px;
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
            transition: background 0.3s ease;
        }
        button:hover {
            background: #45a049;
        }
        button:disabled {
            background: #ccc;
            cursor: not-allowed;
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
        .loading .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #4CAF50;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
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
        .advanced-controls {
            background: #f0f0f0;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
        }
        .advanced-controls h3 {
            margin-top: 0;
            color: #333;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎨 Conversor Pontilhista</h1>
        
        <div class="upload-section" id="uploadSection">
            <div class="upload-icon" id="uploadIcon">📷</div>
            <div class="upload-text" id="uploadText">Arraste uma imagem aqui ou clique para selecionar</div>
            <input type="file" id="imageFile" accept="image/*" />
            <img id="imagePreview" class="image-preview" />
        </div>
        
        <div class="mode-section">
            <h3>🎨 Modo de Renderização</h3>
            <div class="radio-group">
                <label><input type="radio" name="mode" value="colorful" checked> Colorido (cores originais da imagem)</label>
                <label><input type="radio" name="mode" value="monochrome"> Monocromático (uma cor)</label>
                <label><input type="radio" name="mode" value="gradient"> Gradiente (duas cores)</label>
            </div>
            
            <div class="color-picker-group" id="colorPickerGroup">
                <div class="color-options">
                    <div class="color-option">
                        <label for="dotColor">Cor dos Pontos:</label>
                        <input type="color" id="dotColor" value="#000000">
                    </div>
                    <div class="color-option">
                        <label for="bgColor">Cor do Fundo:</label>
                        <input type="color" id="bgColor" value="#ffffff">
                    </div>
                </div>
            </div>
            
            <div class="gradient-group" id="gradientGroup">
                <h4>🎨 Cores do Gradiente dos Pontos</h4>
                <div class="gradient-colors">
                    <div>
                        <label for="gradientColor1">Cor 1 (Sombras):</label>
                        <input type="color" id="gradientColor1" value="#000080">
                    </div>
                    <div>
                        <label for="gradientColor2">Cor 2 (Luzes):</label>
                        <input type="color" id="gradientColor2" value="#FFD700">
                    </div>
                </div>
                
                <h4>🖼️ Cor do Fundo</h4>
                <div class="color-options">
                    <div class="color-option">
                        <label for="gradientBgColor">Cor do Fundo:</label>
                        <input type="color" id="gradientBgColor" value="#ffffff">
                    </div>
                </div>
                
                <div class="gradient-direction">
                    <label for="gradientDirection">Direção do Gradiente:</label>
                    <select id="gradientDirection">
                        <option value="horizontal">Horizontal (esquerda → direita)</option>
                        <option value="vertical">Vertical (cima → baixo)</option>
                        <option value="diagonal1">Diagonal ↘</option>
                        <option value="diagonal2">Diagonal ↙</option>
                        <option value="radial">Radial (centro → bordas)</option>
                    </select>
                </div>
                <div class="control-group">
                    <label for="gradientInfluence">Intensidade do Gradiente: <span id="gradientInfluenceValue">0.7</span></label>
                    <input type="range" id="gradientInfluence" min="0" max="1" step="0.1" value="0.7">
                    <small style="color: #666; font-size: 12px; display: block; margin-top: 5px;">
                        0 = gradiente suave (cores "fora da imagem"), 1 = gradiente intenso (cores "dentro da imagem")
                    </small>
                </div>
            </div>
        </div>
        
        <div class="controls">
            <div class="control-group">
                <label for="dotSize">Tamanho dos Pontos: <span id="dotSizeValue">8</span></label>
                <input type="range" id="dotSize" min="1" max="50" value="8">
            </div>
            
            <div class="control-group">
                <label for="spacing">Espaçamento: <span id="spacingValue">12</span></label>
                <input type="range" id="spacing" min="0" max="50" value="12">
            </div>
            
            <div class="control-group">
                <label for="minDotSize">Tamanho Mínimo (fundo): <span id="minDotSizeValue">2</span></label>
                <input type="range" id="minDotSize" min="0" max="8" value="2">
            </div>
        </div>
        
        <div class="advanced-controls">
            <h3>⚙️ Controles Avançados</h3>
            <div class="controls">
                <div class="control-group">
                    <label for="brightness">Brilho: <span id="brightnessValue">1.0</span></label>
                    <input type="range" id="brightness" min="0.3" max="2.0" step="0.1" value="1.0">
                </div>
                
                <div class="control-group">
                    <label for="contrast">Contraste: <span id="contrastValue">1.0</span></label>
                    <input type="range" id="contrast" min="0.5" max="2.0" step="0.1" value="1.0">
                </div>
                
                <div class="control-group">
                    <label for="saturation">Saturação: <span id="saturationValue">1.0</span></label>
                    <input type="range" id="saturation" min="0" max="2.0" step="0.1" value="1.0">
                </div>
                
                <div class="control-group">
                    <label for="exportFormat">Formato de Exportação:</label>
                    <select id="exportFormat">
                        <option value="svg">SVG (Vetorial)</option>
                        <option value="png">PNG (Imagem)</option>
                    </select>
                </div>
            </div>
        </div>
        
        <div style="text-align: center;">
            <button onclick="convertImage()" id="convertBtn">Converter Imagem</button>
            <button onclick="downloadResult()" id="downloadBtn" style="display: none;">Download Resultado</button>
        </div>
        
        <div class="loading" id="loading">
            <div class="spinner"></div>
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
        
        // Elementos DOM
        const uploadSection = document.getElementById('uploadSection');
        const fileInput = document.getElementById('imageFile');
        const imagePreview = document.getElementById('imagePreview');
        const uploadIcon = document.getElementById('uploadIcon');
        const uploadText = document.getElementById('uploadText');

        // Event listener para mudança no input de arquivo
        fileInput.addEventListener('change', function(e) {
            e.stopPropagation();
            if (this.files.length > 0) {
                handleFileSelect(this.files[0]);
            }
        });
        
        // Eventos de drag and drop APENAS na seção de upload
        uploadSection.addEventListener('dragover', function(e) {
            e.preventDefault();
            e.stopPropagation();
            this.classList.add('drag-over');
        });
        
        uploadSection.addEventListener('dragleave', function(e) {
            e.preventDefault();
            e.stopPropagation();
            // Só remove se realmente saiu da área
            if (!this.contains(e.relatedTarget)) {
                this.classList.remove('drag-over');
            }
        });
        
        uploadSection.addEventListener('drop', function(e) {
            e.preventDefault();
            e.stopPropagation();
            this.classList.remove('drag-over');
            
            const files = e.dataTransfer.files;
            if (files.length > 0 && files[0].type.startsWith('image/')) {
                fileInput.files = files;
                handleFileSelect(files[0]);
            }
        });
        
        function handleFileSelect(file) {
            if (file && file.type.startsWith('image/')) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    imagePreview.src = e.target.result;
                    imagePreview.style.display = 'block';
                    uploadSection.classList.add('has-image');
                    uploadIcon.textContent = '✅';
                    uploadText.textContent = `Imagem selecionada: ${file.name}`;
                };
                reader.onerror = function() {
                    alert('Erro ao carregar a imagem. Tente novamente.');
                };
                reader.readAsDataURL(file);
            } else {
                alert('Por favor, selecione um arquivo de imagem válido.');
            }
        }

        // Atualizar valores dos sliders
        const sliders = [
            'dotSize', 'spacing', 'contrast', 'minDotSize', 
            'brightness', 'saturation', 'gradientInfluence'
        ];
        
        sliders.forEach(id => {
            const slider = document.getElementById(id);
            const valueSpan = document.getElementById(id + 'Value');
            if (slider && valueSpan) {
                slider.oninput = function() {
                    valueSpan.textContent = this.value;
                }
            }
        });
        
        // Mostrar/ocultar controles baseado no modo
        document.querySelectorAll('input[name="mode"]').forEach(radio => {
            radio.addEventListener('change', function() {
                const colorGroup = document.getElementById('colorPickerGroup');
                const gradientGroup = document.getElementById('gradientGroup');
                
                // Esconder todos primeiro
                colorGroup.classList.remove('active');
                gradientGroup.classList.remove('active');
                
                // Mostrar o apropriado
                if (this.value === 'monochrome') {
                    colorGroup.classList.add('active');
                } else if (this.value === 'gradient') {
                    gradientGroup.classList.add('active');
                }
            });
        });

        function convertImage() {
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
            formData.append('brightness', document.getElementById('brightness').value);
            formData.append('saturation', document.getElementById('saturation').value);
            formData.append('min_dot_size', document.getElementById('minDotSize').value);
            formData.append('export_format', document.getElementById('exportFormat').value);
            
            // Modo e configurações específicas
            const mode = document.querySelector('input[name="mode"]:checked').value;
            formData.append('mode', mode);
            
            if (mode === 'monochrome') {
                formData.append('dot_color', document.getElementById('dotColor').value);
                formData.append('bg_color', document.getElementById('bgColor').value);
            } else if (mode === 'gradient') {
                formData.append('gradient_color1', document.getElementById('gradientColor1').value);
                formData.append('gradient_color2', document.getElementById('gradientColor2').value);
                formData.append('gradient_bg_color', document.getElementById('gradientBgColor').value);
                formData.append('gradient_direction', document.getElementById('gradientDirection').value);
                formData.append('gradient_influence', document.getElementById('gradientInfluence').value);
            }

            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').style.display = 'none';
            document.getElementById('convertBtn').disabled = true;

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
                document.getElementById('convertBtn').disabled = false;
            })
            .catch(error => {
                console.error('Erro:', error);
                alert('Erro ao processar imagem: ' + error.message);
                document.getElementById('loading').style.display = 'none';
                document.getElementById('convertBtn').disabled = false;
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

def rgb_to_hex(rgb):
    """Converte RGB para hexadecimal"""
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

def interpolate_color(color1, color2, factor):
    """Interpola entre duas cores"""
    return tuple(int(color1[i] + (color2[i] - color1[i]) * factor) for i in range(3))

def get_gradient_factor(x, y, width, height, direction):
    """Calcula o fator do gradiente baseado na posição e direção"""
    if direction == 'horizontal':
        return x / width
    elif direction == 'vertical':
        return y / height
    elif direction == 'diagonal1':  # ↘
        return (x + y) / (width + height)
    elif direction == 'diagonal2':  # ↙
        return (width - x + y) / (width + height)
    elif direction == 'radial':
        center_x, center_y = width / 2, height / 2
        max_distance = math.sqrt((width/2)**2 + (height/2)**2)
        distance = math.sqrt((x - center_x)**2 + (y - center_y)**2)
        return min(distance / max_distance, 1.0)
    return 0

def enhance_image(image, brightness=1.0, contrast=1.0, saturation=1.0):
    """Aplica melhorias à imagem"""
    if brightness != 1.0:
        enhancer = ImageEnhance.Brightness(image)
        image = enhancer.enhance(brightness)
    
    if contrast != 1.0:
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(contrast)
    
    if saturation != 1.0:
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(saturation)
    
    return image

def create_pointillism_effect(image, dot_size=8, spacing=12, brightness=1.0, contrast=1.0, 
                            saturation=1.0, mode='colorful', dot_color='#000000', bg_color='#ffffff',
                            gradient_color1='#000080', gradient_color2='#FFD700', 
                            gradient_bg_color='#ffffff',
                            gradient_direction='horizontal', gradient_influence=0.7, min_dot_size=2):
    """
    Cria efeito pontilhista na imagem com controle separado de cores
    """
    # Converter para RGB se necessário
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Aplicar melhorias à imagem
    image = enhance_image(image, brightness, contrast, saturation)
    
    # Redimensionar se muito grande (para performance)
    max_size = 1200
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    width, height = image.size
    
    # Converter para array numpy
    img_array = np.array(image)
    
    # Preparar cores baseado no modo
    if mode == 'monochrome':
        dot_rgb = hex_to_rgb(dot_color)
        bg_rgb = hex_to_rgb(bg_color)
    elif mode == 'gradient':
        grad_color1 = hex_to_rgb(gradient_color1)
        grad_color2 = hex_to_rgb(gradient_color2)
        bg_rgb = hex_to_rgb(gradient_bg_color)
    
    # Criar fundo baseado no modo
    if mode == 'monochrome':
        # Fundo com cor selecionada
        result = Image.new('RGB', (width, height), bg_rgb)
    elif mode == 'gradient':
        # Fundo sólido com cor selecionada
        result = Image.new('RGB', (width, height), bg_rgb)
    else:
        # Fundo branco padrão para modo colorido
        result = Image.new('RGB', (width, height), 'white')
    
    draw = ImageDraw.Draw(result)
    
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
                
                # Determinar cor e tamanho baseado no modo
                if mode == 'colorful':
                    point_size = int(dot_size * (1.2 - intensity))
                    point_color = avg_color
                
                elif mode == 'monochrome':
                    if intensity > 0.8:  # Área muito clara
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    
                    point_color = dot_rgb
                
                elif mode == 'gradient':
                    # Calcular fator do gradiente para esta posição
                    gradient_factor = get_gradient_factor(x, y, width, height, gradient_direction)
                    
                    if intensity > 0.8:
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    
                    # Aplicar intensidade do gradiente:
                    # gradient_influence próximo de 0: gradiente suave (cores "fora")
                    # gradient_influence próximo de 1: gradiente intenso (cores "dentro")
                    
                    # Expandir ou comprimir o gradiente baseado na intensidade
                    if gradient_influence < 0.5:
                        # Gradiente suave: expandir além dos limites da imagem
                        expanded_factor = (gradient_factor - 0.5) * (1 + (1 - gradient_influence)) + 0.5
                        expanded_factor = max(0, min(1, expanded_factor))
                    else:
                        # Gradiente intenso: comprimir dentro da imagem
                        compression = gradient_influence * 2  # 1 a 2
                        compressed_factor = (gradient_factor - 0.5) * compression + 0.5
                        compressed_factor = max(0, min(1, compressed_factor))
                        expanded_factor = compressed_factor
                    
                    point_color = interpolate_color(grad_color1, grad_color2, expanded_factor)
                
                point_size = max(min_dot_size, min(point_size, dot_size))
                
                # Desenhar ponto circular
                if point_size > 0:
                    x1 = x - point_size // 2
                    y1 = y - point_size // 2
                    x2 = x + point_size // 2
                    y2 = y + point_size // 2
                    
                    draw.ellipse([x1, y1, x2, y2], fill=point_color)
    
    return result

def create_pointillism_svg(image, dot_size=8, spacing=12, brightness=1.0, contrast=1.0, 
                         saturation=1.0, mode='colorful', dot_color='#000000', bg_color='#ffffff',
                         gradient_color1='#000080', gradient_color2='#FFD700', 
                         gradient_bg_color='#ffffff',
                         gradient_direction='horizontal', gradient_influence=0.7, min_dot_size=2):
    """
    Cria efeito pontilhista em formato SVG com controle separado de cores
    """
    # Converter para RGB se necessário
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Aplicar melhorias à imagem
    image = enhance_image(image, brightness, contrast, saturation)
    
    # Redimensionar se muito grande (para performance)
    max_size = 800  # Menor para SVG
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    width, height = image.size
    
    # Converter para array numpy
    img_array = np.array(image)
    
    # Criar SVG
    root = ET.Element('svg')
    root.set('xmlns', 'http://www.w3.org/2000/svg')
    root.set('width', str(width))
    root.set('height', str(height))
    root.set('viewBox', f'0 0 {width} {height}')
    
    # Criar fundo baseado no modo
    if mode == 'monochrome':
        # Fundo com cor selecionada
        rect = ET.SubElement(root, 'rect')
        rect.set('width', '100%')
        rect.set('height', '100%')
        rect.set('fill', bg_color)
    elif mode == 'gradient':
        # Fundo sólido com cor selecionada
        rect = ET.SubElement(root, 'rect')
        rect.set('width', '100%')
        rect.set('height', '100%')
        rect.set('fill', gradient_bg_color)
    else:
        # Fundo branco padrão
        rect = ET.SubElement(root, 'rect')
        rect.set('width', '100%')
        rect.set('height', '100%')
        rect.set('fill', 'white')
    
    # Preparar cores para modos especiais
    if mode == 'gradient':
        grad_color1 = hex_to_rgb(gradient_color1)
        grad_color2 = hex_to_rgb(gradient_color2)
    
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
                
                # Determinar cor e tamanho baseado no modo
                if mode == 'colorful':
                    point_size = int(dot_size * (1.2 - intensity))
                    color = f'rgb({avg_color[0]},{avg_color[1]},{avg_color[2]})'
                
                elif mode == 'monochrome':
                    if intensity > 0.8:
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    color = dot_color
                
                elif mode == 'gradient':
                    # Calcular fator do gradiente
                    gradient_factor = get_gradient_factor(x, y, width, height, gradient_direction)
                    
                    if intensity > 0.8:
                        point_size = min_dot_size
                    else:
                        point_size = int(dot_size * (1.2 - intensity))
                    
                    # Aplicar intensidade do gradiente (mesma lógica do PNG)
                    if gradient_influence < 0.5:
                        # Gradiente suave: expandir além dos limites da imagem
                        expanded_factor = (gradient_factor - 0.5) * (1 + (1 - gradient_influence)) + 0.5
                        expanded_factor = max(0, min(1, expanded_factor))
                    else:
                        # Gradiente intenso: comprimir dentro da imagem
                        compression = gradient_influence * 2  # 1 a 2
                        compressed_factor = (gradient_factor - 0.5) * compression + 0.5
                        compressed_factor = max(0, min(1, compressed_factor))
                        expanded_factor = compressed_factor
                    
                    final_color = interpolate_color(grad_color1, grad_color2, expanded_factor)
                    color = rgb_to_hex(final_color)
                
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
        
        # Parâmetros básicos
        dot_size = int(request.form.get('dot_size', 8))
        spacing = int(request.form.get('spacing', 12))
        min_dot_size = int(request.form.get('min_dot_size', 2))
        export_format = request.form.get('export_format', 'png')
        
        # Parâmetros de melhoria da imagem
        brightness = float(request.form.get('brightness', 1.0))
        contrast = float(request.form.get('contrast', 1.0))
        saturation = float(request.form.get('saturation', 1.0))
        
        # Parâmetros de modo
        mode = request.form.get('mode', 'colorful')
        
        # Parâmetros específicos por modo
        dot_color = request.form.get('dot_color', '#000000')
        bg_color = request.form.get('bg_color', '#ffffff')
        gradient_color1 = request.form.get('gradient_color1', '#000080')
        gradient_color2 = request.form.get('gradient_color2', '#FFD700')
        gradient_bg_color = request.form.get('gradient_bg_color', '#ffffff')
        gradient_direction = request.form.get('gradient_direction', 'horizontal')
        gradient_influence = float(request.form.get('gradient_influence', 0.7))
        
        # Abrir imagem
        image = Image.open(file.stream)
        
        if export_format == 'svg':
            # Gerar SVG
            svg_content = create_pointillism_svg(
                image, dot_size, spacing, brightness, contrast, saturation,
                mode, dot_color, bg_color, gradient_color1, gradient_color2,
                gradient_bg_color, gradient_direction, 
                gradient_influence, min_dot_size
            )
            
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
                image, dot_size, spacing, brightness, contrast, saturation,
                mode, dot_color, bg_color, gradient_color1, gradient_color2,
                gradient_bg_color, gradient_direction, 
                gradient_influence, min_dot_size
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
    print("🎨 Iniciando Conversor Pontilhista Aprimorado...")
    print("📍 Acesse: http://localhost:5000")
    print("✨ Melhorias implementadas:")
    print("   🎨 Seletores separados para cor dos pontos e cor do fundo")
    print("   🌈 Modo gradiente: gradiente apenas nos pontos + fundo sólido")
    print("   📏 Intensidade do gradiente corrigida:")
    print("      - 0 = gradiente suave (cores 'fora da imagem')")
    print("      - 1 = gradiente intenso (cores 'dentro da imagem')")
    print("   🎯 Interface mais intuitiva - removida opção de inversão")
    print("   🔧 Upload de imagens corrigido - sem duplicação de eventos")
    print("💜 Feito com carinho para minha pretinha!")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
