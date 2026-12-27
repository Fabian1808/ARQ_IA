# frozen_string_literal: true

# ARQ-AI - Extension de SketchUp (registrador oficial)
# Compatibilidad: SketchUp 2017+ en Windows (y macOS).

require 'sketchup.rb'
require 'extensions.rb'

module ArqAi
  unless file_loaded?(__FILE__)
    extension = SketchupExtension.new('ARQ-AI', 'arq_ai/main')
    extension.description = 'Panel de solo lectura para inspeccionar seleccion, grupos, componentes, dimensiones y exportar metadatos a JSON/CSV. Incluye colocacion controlada de copias.'
    extension.version = '0.1.0'
    extension.creator = 'ARQ-AI'
    extension.copyright = '2026 ARQ-AI'
    Sketchup.register_extension(extension, true)
    file_loaded(__FILE__)
  end
end
