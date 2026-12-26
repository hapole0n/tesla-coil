"""Six step commutation of a small three phase motor with permanent magnets."""

from .motor import Motor, MotorRun, emf, run, sector, torque_ripple

__all__ = ["Motor", "MotorRun", "emf", "run", "sector", "torque_ripple"]
