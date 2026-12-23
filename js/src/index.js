// index.js — API pública de rpn-astral (Node / ESM).
export { ErrorRPN } from './errores.js';
export {
  SIGNOS, ORBES, FACTORES, DIEZ, REGENTES, a360, texto_sg, domitud,
  casa_de_domitud, casa_por_cuspides, normalizar_carta,
} from './carta.js';
export {
  Recursos, partir_libro, cargar_grados_csv, cargar_genios72_txt,
  cargar_terminos, termino_regular, decanato_de, par_de, num_genio72,
} from './tablas.js';
export { modelo_jones } from './jones.js';
export * as armonicos from './armonicos.js';
export {
  PLANETAS, ONDAS, COLORES, punto_armonico, carta_armonica, diferencia_armonica,
  conjuncion_armonica, curva, calcular_curvas, fechas_jd,
  muestrear_posiciones, calcular_harmograma, posiciones_con_motor,
  calcular_harmograma_motor, dibujar, svg_harmograma,
} from './armonicos.js';
export {
  Pila, Contexto, ejecutar_tokens, ejecutar_linea, partir_parrafos,
  leer_dialecto, leer_vars, ejecutar_modulo, ejecutar_modulo_detallado,
  texto_plano, DIALECTOS,
} from './interprete.js';
