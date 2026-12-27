# frozen_string_literal: true

require 'json'
require 'sketchup.rb'
require File.join(__dir__, 'extractor')
require File.join(__dir__, 'exporter')
require File.join(__dir__, 'array_tool')

module ArqAi
  module Main
    DIALOG_PATH = File.join(__dir__, 'dialog.html')

    def self.show_panel
      if @dialog && @dialog.visible?
        @dialog.bring_to_front
        return
      end

      @dialog = UI::HtmlDialog.new(
        dialog_title: 'ARQ-AI - Herramientas 3D',
        preferences_key: 'com.arqai.sketchup.panel',
        scrollable: true,
        resizable: true,
        width: 520,
        height: 460
      )
      @dialog.set_file(DIALOG_PATH)

      @dialog.add_action_callback('inspect_model') do |_ctx|
        data = ArqAi::Extractor.extract_model
        send_to_dialog(data)
      end

      @dialog.add_action_callback('inspect_selection') do |_ctx|
        data = ArqAi::Extractor.extract_selection
        send_to_dialog(data)
      end

      @dialog.add_action_callback('export_json') do |_ctx|
        ArqAi::Exporter.prompt_and_export(:json)
      end

      @dialog.add_action_callback('export_csv') do |_ctx|
        ArqAi::Exporter.prompt_and_export(:csv)
      end

      @dialog.add_action_callback('run_array') do |_ctx|
        ArqAi::ArrayTool.run
      end

      @dialog.show
    end

    def self.send_to_dialog(payload)
      return unless @dialog && @dialog.visible?

      @dialog.execute_script("window.arqaiRender(#{JSON.generate(payload)});")
    end

    def self.show_selection_summary
      data = ArqAi::Extractor.extract_selection
      bounds_text = if data[:bounds]
                      "#{data[:bounds][:width]} x #{data[:bounds][:depth]} x #{data[:bounds][:height]} #{data[:units]}"
                    else
                      'sin caja envolvente'
                    end
      UI.messagebox(
        "Seleccion actual: #{data[:selection_count]} entidad(es)\n" \
        "Grupos/Componentes: #{data[:items].length}\n" \
        "Dimensiones: #{bounds_text}\n" \
        "Unidades: #{data[:units_label]} (#{data[:units]})"
      )
    end

    def self.show_model_summary
      data = ArqAi::Extractor.extract_model
      s = data[:summary]
      UI.messagebox(
        "Modelo: #{data[:source_model]}\n" \
        "Unidades: #{data[:units_label]} (#{data[:units]})\n" \
        "Grupos: #{s[:groups]}\n" \
        "Componentes: #{s[:components]}\n" \
        "Dimensiones/cotas: #{s[:dimensions]}\n\n" \
        "Solo lectura: el modelo no fue modificado."
      )
    end

    unless file_loaded?(__FILE__)
      menu = UI.menu('Extensions').add_submenu('ARQ-AI')
      menu.add_item('Abrir panel de herramientas') { show_panel }
      menu.add_separator
      menu.add_item('Resumen del modelo') { show_model_summary }
      menu.add_item('Leer seleccion actual') { show_selection_summary }
      menu.add_item('Colocar copias de componente...') { ArqAi::ArrayTool.run }
      menu.add_separator
      menu.add_item('Exportar metadatos a JSON...') { ArqAi::Exporter.prompt_and_export(:json) }
      menu.add_item('Exportar metadatos a CSV...') { ArqAi::Exporter.prompt_and_export(:csv) }
      file_loaded(__FILE__)
    end
  end
end
