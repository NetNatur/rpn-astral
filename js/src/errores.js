// errores.js — error del lenguaje RPN.
export class ErrorRPN extends Error {
  constructor(m) {
    super(m);
    this.name = 'ErrorRPN';
  }
}
