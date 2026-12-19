class StructureMassCalculator:
    def __init__(self, span: float, aspect_ratio: float) -> None:
        """
        Initialize the StructureMassCalculator with wing span and aspect ratio.
        
        Args:
            span (float): The wingspan measurement.
            aspect_ratio (float): The aspect ratio of the wing.
        """
        self.span: float = span
        self.aspect_ratio: float = aspect_ratio

    def run(self) -> float:
        """
        Calculate the structure mass based on span and aspect ratio using empirical constants.
        
        Returns:
            float: The calculated structural mass.
        """
        # Empirical constants for the mass calculation
        c1: float = 12.5
        c2: float = 15.0
        
        return c1 * self.span + c2 * self.aspect_ratio
