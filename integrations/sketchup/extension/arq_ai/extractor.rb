# frozen_string_literal: true

require 'time'

module ArqAi
  module Extractor
    INCH_TO_METER = 0.0254

    UNIT_MAP = {
      0 => { symbol: 'in', label: 'pulgadas', factor_from_inch: 1.0 },
      1 => { symbol: 'ft', label: 'pies', factor_from_inch: 1.0 / 12.0 },
      2 => { symbol: 'mm', label: 'milimetros', factor_from_inch: 25.4 },
      3 => { symbol: 'cm', label: 'centimetros', factor_from_inch: 2.54 },
      4 => { symbol: 'm', label: 'metros', factor_from_inch: 0.0254 },
      5 => { symbol: 'yd', label: 'yardas', factor_from_inch: 1.0 / 36.0 }
    }.freeze

    def self.unit_info(model)
      units_opt = model.options['UnitsOptions']
      code = units_opt ? units_opt['LengthUnit'].to_i : -1
      info = UNIT_MAP[code]
      if info
        info.merge(code: code, known: true)
      else
        { code: code, symbol: 'unitless', label: 'sin unidades conocidas', factor_from_inch: nil, known: false }
      end
    end

    def self.convert_inch(value_in, unit)
      return nil unless value_in.is_a?(Numeric)
      return nil unless unit[:known] && unit[:factor_from_inch]

      (value_in.to_f * unit[:factor_from_inch]).round(4)
    end

    def self.inch_to_m(value_in)
      return nil unless value_in.is_a?(Numeric)

      (value_in.to_f * INCH_TO_METER).round(4)
    end

    def self.entity_tag_name(entity)
      return entity.layer.name if entity.respond_to?(:layer) && entity.layer

      ''
    end

    def self.instance_record(entity, unit)
      bounds = entity.bounds
      origin = entity.transformation.origin
      xa = entity.transformation.xaxis.length
      ya = entity.transformation.yaxis.length
      za = entity.transformation.zaxis.length
      is_component = entity.is_a?(Sketchup::ComponentInstance)

      {
        kind: is_component ? 'ComponentInstance' : 'Group',
        entity_id: entity.entityID.to_s,
        name: entity.respond_to?(:name) ? entity.name.to_s : '',
        definition: is_component ? entity.definition.name.to_s : '',
        tag: entity_tag_name(entity),
        width: convert_inch(bounds.width, unit),
        depth: convert_inch(bounds.height, unit),
        height: convert_inch(bounds.depth, unit),
        width_m: inch_to_m(bounds.width),
        depth_m: inch_to_m(bounds.height),
        height_m: inch_to_m(bounds.depth),
        origin: [
          convert_inch(origin.x, unit),
          convert_inch(origin.y, unit),
          convert_inch(origin.z, unit)
        ],
        scale: [xa.round(4), ya.round(4), za.round(4)]
      }
    end

    def self.dimension_record(entity, unit)
      dim_type = entity.is_a?(Sketchup::DimensionRadial) ? 'Radial' : 'Linear'
      text = entity.respond_to?(:text) ? entity.text.to_s : ''
      {
        entity_id: entity.entityID.to_s,
        kind: dim_type,
        tag: entity_tag_name(entity),
        text: text,
        units: unit[:symbol]
      }
    end

    def self.extract_selection(model = Sketchup.active_model)
      unit = unit_info(model)
      counts = Hash.new(0)
      items = []

      model.selection.each do |entity|
        counts[entity.typename] += 1
        if entity.is_a?(Sketchup::Group) || entity.is_a?(Sketchup::ComponentInstance)
          items << instance_record(entity, unit)
        end
      end

      bbox = Geom::BoundingBox.new
      model.selection.each { |entity| bbox.add(entity.bounds) if entity.respond_to?(:bounds) }

      {
        source_model: model.title.to_s.empty? ? 'SinTitulo.skp' : model.title.to_s,
        units: unit[:symbol],
        units_label: unit[:label],
        units_known: unit[:known],
        selection_count: model.selection.length,
        counts_by_type: counts,
        bounds: bbox.empty? ? nil : {
          width: convert_inch(bbox.width, unit),
          depth: convert_inch(bbox.height, unit),
          height: convert_inch(bbox.depth, unit),
          width_m: inch_to_m(bbox.width),
          depth_m: inch_to_m(bbox.height),
          height_m: inch_to_m(bbox.depth)
        },
        items: items
      }
    end

    def self.extract_model(model = Sketchup.active_model)
      unit = unit_info(model)
      groups_and_components = []
      dimensions = []
      warnings = []

      model.active_entities.each do |entity|
        if entity.is_a?(Sketchup::Group) || entity.is_a?(Sketchup::ComponentInstance)
          groups_and_components << instance_record(entity, unit)
        elsif entity.is_a?(Sketchup::DimensionLinear) || entity.is_a?(Sketchup::DimensionRadial)
          dimensions << dimension_record(entity, unit)
        end
      end

      unless unit[:known]
        warnings << 'No se pudieron determinar las unidades del modelo; verifique Window -> Model Info -> Units.'
      end
      if groups_and_components.empty?
        warnings << 'No se encontraron grupos ni componentes en el contexto activo.'
      end

      {
        source_model: model.title.to_s.empty? ? 'SinTitulo.skp' : model.title.to_s,
        model_path: model.path.to_s,
        sketchup_version: Sketchup.version.to_s,
        extracted_at_utc: Time.now.utc.iso8601,
        method: 'SketchUp Ruby API (solo lectura sobre contexto activo)',
        internal_source_units: 'SketchUp internal inches (in)',
        units: unit[:symbol],
        units_label: unit[:label],
        units_known: unit[:known],
        disclaimer: 'Observaciones geometricas/3D de solo lectura. No certifica normativa ni sustituye revision profesional.',
        summary: {
          groups_and_components: groups_and_components.length,
          groups: groups_and_components.count { |r| r[:kind] == 'Group' },
          components: groups_and_components.count { |r| r[:kind] == 'ComponentInstance' },
          dimensions: dimensions.length
        },
        items: groups_and_components,
        dimensions: dimensions,
        warnings: warnings
      }
    end
  end
end
