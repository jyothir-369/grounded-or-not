#!/usr/bin/env python3
"""
Grounded or Not — Take-Home Assessment Checker
A small, explainable checker for customer-support AI assistant answers against reference policy documents.
"""

import argparse
import json
import re
import sys
from typing import Dict, List, Tuple, Any, Set

# Basic English stopwords for keyword filtering
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "with",
    "by", "from", "up", "about", "into", "over", "after", "is", "are", "was",
    "were", "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "shall", "should", "can", "could", "may", "might", "must",
    "that", "this", "these", "those", "it", "its", "they", "them", "their",
    "you", "your", "he", "she", "we", "our", "us", "not", "no", "so", "if",
    "as", "of", "than", "too", "very", "just", "can"
}

def normalize_text(text: str) -> str:
    """Normalize text by converting to lowercase, removing punctuation, and collapsing whitespace."""
    if not text:
        return ""
    # Lowercase
    text = text.lower()
    # Remove punctuation except alphanumeric and spaces
    text = re.sub(r'[^\w\s]', ' ', text)
    # Collapse whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def extract_claims(answer_text: str) -> List[str]:
    """Split answer text into individual reviewable claims/sentences."""
    if not answer_text:
        return []

    # Split by common sentence delimiters (. ! ? newline bullet points)
    # Also handle bullet points like "-", "*", numbers like "1."
    raw_parts = re.split(r'(?<=[.!?])\s+|\n+[-*]?\s*|\n+\d+\.\s*', answer_text)

    claims = []
    for part in raw_parts:
        cleaned = part.strip()
        # Remove leading bullet markers or numbers if remaining
        cleaned = re.sub(r'^([-*]|\d+\.)\s*', '', cleaned).strip()
        if cleaned and len(cleaned) > 3: # Ignore tiny fragments
            claims.append(cleaned)

    return claims

def extract_reference_sentences(reference_text: str) -> List[str]:
    """Split reference text into individual sentence spans."""
    if not reference_text:
        return []
    raw_parts = re.split(r'(?<=[.!?])\s+|\n+', reference_text)
    sentences = [p.strip() for p in raw_parts if p.strip() and len(p.strip()) > 3]
    return sentences

def stem_word(w: str) -> str:
    """Simple heuristic stemmer for English pluralization/suffixes."""
    if w.endswith('ies') and len(w) > 4:
        return w[:-3] + 'y'
    if w.endswith('es') and len(w) > 3:
        return w[:-2]
    if w.endswith('s') and len(w) > 3 and not w.endswith('ss'):
        return w[:-1]
    return w

def get_content_words(text: str) -> Set[str]:
    """Extract non-stop content words and their stems from text."""
    norm = normalize_text(text)
    words = norm.split()
    return {stem_word(w) for w in words if w not in STOPWORDS and len(w) > 1}

def evaluate_claim(claim: str, ref_sentences: List[str]) -> Dict[str, Any]:
    """
    Evaluate a single claim against reference sentences.
    Returns verdict, reason, and best matching evidence span.
    """
    claim_words = get_content_words(claim)
    if not claim_words:
        return {
            "claim": claim,
            "verdict": "UNSUPPORTED",
            "reason": "Claim contains no substantive content words.",
            "evidence": None
        }

    best_match_score = 0.0
    best_sentence = None
    best_overlap_words = set()

    for ref_sent in ref_sentences:
        ref_words = get_content_words(ref_sent)
        if not ref_words:
            continue

        # Calculate overlap (Jaccard or proportion of claim words present in reference)
        intersection = claim_words.intersection(ref_words)
        # Proportion of claim words covered by reference
        coverage = len(intersection) / len(claim_words) if claim_words else 0.0

        # Also check exact phrase or substring match bonus
        norm_claim = normalize_text(claim)
        norm_ref = normalize_text(ref_sent)

        # Give extra weight if key parts match
        score = coverage
        if norm_claim in norm_ref:
            score = 1.0

        if score > best_match_score:
            best_match_score = score
            best_sentence = ref_sent
            best_overlap_words = intersection

    # Check for potential unsupported specific entities/numbers in claim that are missing from reference
    # e.g., numbers, specific currencies, time periods (like "24 hours", "100%", etc.)
    claim_numbers = set(re.findall(r'\b\d+\b', claim))
    ref_numbers = set()
    if best_sentence:
        ref_numbers = set(re.findall(r'\b\d+\b', best_sentence))

    has_unsupported_numbers = False
    if claim_numbers and not claim_numbers.issubset(ref_numbers):
        # Numbers in claim not found in evidence
        has_unsupported_numbers = True

    # Determine verdict based on score and number/detail check
    if best_match_score >= 0.70 and not has_unsupported_numbers:
        verdict = "SUPPORTED"
        reason = f"The reference directly supports the claim (content word overlap: {int(best_match_score * 100)}%)."
    elif best_match_score >= 0.45 and not has_unsupported_numbers:
        verdict = "PARTIALLY_SUPPORTED"
        reason = f"The reference partially supports the claim, but some details or phrasing extend beyond the evidence (overlap: {int(best_match_score * 100)}%)."
    else:
        verdict = "UNSUPPORTED"
        if has_unsupported_numbers:
            reason = "The claim introduces unverified or contradictory numbers, deadlines, or terms absent from the reference."
        else:
            reason = "No adequate supporting evidence found in the reference document for this claim."

    return {
        "claim": claim,
        "verdict": verdict,
        "reason": reason,
        "evidence": best_sentence if best_match_score > 0.2 else None
    }

def check_grounding(reference_text: str, answer_text: str) -> Dict[str, Any]:
    """
    Evaluate all claims in the AI answer against the reference document.
    """
    ref_sentences = extract_reference_sentences(reference_text)
    claims = extract_claims(answer_text)

    results = []
    for claim in claims:
        evaluation = evaluate_claim(claim, ref_sentences)
        results.append(evaluation)

    return {
        "reference_summary": f"Loaded {len(ref_sentences)} reference sentence(s).",
        "total_claims": len(claims),
        "results": results
    }

def main():
    parser = argparse.ArgumentParser(description="Grounded or Not — Customer Support AI Answer Checker")
    parser.add_argument("--ref", help="Path to reference policy text file")
    parser.add_argument("--ans", help="Path to AI answer text file")
    parser.add_argument("--cases", help="Path to JSON file containing test cases", default=None)
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    if args.cases:
        try:
            with open(args.cases, 'r', encoding='utf-8') as f:
                cases_data = json.load(f)

            output = []
            cases_list = cases_data if isinstance(cases_data, list) else cases_data.get("cases", [])
            for idx, case in enumerate(cases_list):
                ref = case.get("reference", "")
                ans = case.get("answer", "")
                expected = case.get("expected_verdict", None)
                res = check_grounding(ref, ans)
                output.append({
                    "case_id": case.get("id", idx + 1),
                    "description": case.get("description", ""),
                    "expected_verdict": expected,
                    "evaluation": res
                })

            if args.json or True: # Default or json requested
                print(json.dumps(output, indent=2))
            return
        except Exception as e:
            print(f"Error loading cases file: {e}", file=sys.stderr)
            sys.exit(1)

    if args.ref and args.ans:
        try:
            with open(args.ref, 'r', encoding='utf-8') as f:
                ref_text = f.read()
            with open(args.ans, 'r', encoding='utf-8') as f:
                ans_text = f.read()

            res = check_grounding(ref_text, ans_text)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print("=== Grounded or Not: Verification Report ===")
                print(f"Total Claims Evaluated: {res['total_claims']}\n")
                for i, r in enumerate(res["results"], 1):
                    print(f"Claim {i}: {r['claim']}")
                    print(f"  Verdict:  {r['verdict']}")
                    print(f"  Reason:   {r['reason']}")
                    if r['evidence']:
                        print(f"  Evidence: \"{r['evidence']}\"")
                    print()
        except Exception as e:
            print(f"Error reading input files: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
