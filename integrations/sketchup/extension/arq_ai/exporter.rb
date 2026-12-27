# frozen_string_literal: true

require 'csv'
require 'json'

module ArqAi
  module Exporter
    def self.save_json(data, path)
      File.open(path, 'w:UTF-8') do |file|
        file.write(JSON.pretty_generate(data))
      end
      path
    end

    def self.save_csv(data, path)
      CSV.open(path, 'w:UTF-8') do |csv|
        csv << [
          'entity_id',
          'kind',
          'name',
          'definition',
          'tag',
          'width',
          'depth',
          'height',
          'width_m',
          'depth_m',
          'height_m',
          'units',
          'origin_x',
          'origin_y',
          'origin_z',
          'scale_x',
          'scale_y',
          'scale_z'
        ]
        Array(data[:items]).each do |item|
          origin = Array(item[:origin])
          scale = Array(item[:scale])
          csv << [
            item[:entity_id],
            item[:kind],
            item[:name],
            item[:definition],
            item[:tag],
            item[:width],
            item[:depth],
            item[:height],
            item[:width_m],
            item[:depth_m],
            item[:height_m],
            data[:units],
            origin[0],
            origin[1],
            origin[2],
            scale[0],
            scale[1],
            scale[2]
          ]
        end
      end
      path
    end

    def self.prompt_and_export(format, model = Sketchup.active_model)
      data = ArqAi::Extractor.extract_model(model)
      base_name = data[:source_model].sub(/\.skp$/i, '')
      ext = format == :csv ? 'csv' : 'json'
      default_name = "#{base_name}_arqai.#{ext}"
      path = UI.savepanel("Exportar metadatos ARQ-AI (#{ext.upcase})", '', default_name)
      return nil if path.nil? || path.empty?

      path = "#{path}.#{ext}" unless path.downcase.end_with?(".#{ext}")
      if format == :csv
        save_csv(data, path)
      else
        save_json(data, path)
      end
      UI.messagebox(
        "Exportacion completada (#{ext.upcase}).\n" \
        "Elementos: #{data[:summary][:groups_and_components]}\n" \
        "Unidades: #{data[:units_label]} (#{data[:units]})\n" \
        "Archivo: #{path}\n\n" \
        "El modelo original no fue modificado."
      )
      path
    end
  end
end
