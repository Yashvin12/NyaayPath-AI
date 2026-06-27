import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { chatService } from '../../services/api';

export function IntakeSubmitter({ extractedFacts }) {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const handleFinalizeIntake = async () => {
    setIsLoading(true);
    setError(null);

    try {
      // Maps to the strict FastAPI CaseCreate Pydantic schema
      // BUG FIX: claim_amount must be > 0 (backend gt=0 constraint).
      // parseFloat(undefined) = NaN; NaN || 0.0 = 0.0 which the backend rejects with 422.
      const rawAmount = parseFloat(extractedFacts.amount);
      const payload = {
        title: extractedFacts.title || "New Legal Case",
        description: extractedFacts.description || "No description provided.",
        incident_date: extractedFacts.date || new Date().toISOString().split('T')[0],
        claim_amount: (Number.isFinite(rawAmount) && rawAmount > 0) ? rawAmount : 1.0,
        category: extractedFacts.category || "General"
      };

      const response = await chatService.submitCase(payload);
      
      // Navigate to dashboard or directly to the new case Legal GPS
      navigate(`/legal-gps/${response.id}`);
    } catch (err) {
      console.error("Failed to submit case:", err);
      setError("Failed to save your case. Please try again later.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-4 mt-6">
      {error && (
        <div className="text-red-500 text-sm bg-red-500/10 border border-red-500/20 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}
      
      <button 
        onClick={handleFinalizeIntake}
        disabled={isLoading}
        className="bg-orange-500 text-white px-8 py-3.5 rounded-xl font-bold transition-all hover:scale-105 hover:bg-orange-400 disabled:opacity-50 disabled:hover:scale-100"
      >
        {isLoading ? 'Saving Case to Database...' : 'Finalize & View Legal GPS'}
      </button>
    </div>
  );
}
