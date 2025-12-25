python -m swebench.harness.run_evaluation \
--dataset_name princeton-nlp/SWE-bench_Verified \
--predictions_path gold \
--max_workers 24 \
--test_patches ../results/test_testgen/output_0_processed.jsonl \
--run_id test_001