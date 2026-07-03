from __future__ import annotations

import argparse

from pyspark.ml import Pipeline
from pyspark.ml.classification import RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import OneHotEncoder, StringIndexer, VectorAssembler

from spark.common.spark_session import build_spark


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Spark MLlib win probability model.")
    parser.add_argument("--features", required=True)
    parser.add_argument("--model-output", required=True)
    args = parser.parse_args()

    spark = build_spark("CrickIntelTrainWinModel")
    df = spark.read.parquet(args.features).select(
        "venue",
        "match_type",
        "batting_team",
        "bowling_team",
        "innings",
        "over",
        "ball",
        "innings_runs",
        "innings_wickets",
        "current_run_rate",
        "pressure_index",
        "batting_team_won",
    ).dropna()

    categorical = ["venue", "match_type", "batting_team", "bowling_team"]
    indexers = [StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep") for c in categorical]
    encoders = [OneHotEncoder(inputCol=f"{c}_idx", outputCol=f"{c}_vec") for c in categorical]
    numeric = ["innings", "over", "ball", "innings_runs", "innings_wickets", "current_run_rate", "pressure_index"]
    assembler = VectorAssembler(
        inputCols=[f"{c}_vec" for c in categorical] + numeric,
        outputCol="features",
        handleInvalid="keep",
    )
    from pyspark.ml.classification import GBTClassifier, RandomForestClassifier
    
    # Advanced ensemble model / high-accuracy GBT
    model = GBTClassifier(
        featuresCol="features",
        labelCol="batting_team_won",
        maxIter=100,  # More iterations for higher accuracy
        maxDepth=10,  # Deeper trees
        stepSize=0.1,
        seed=42,
    )

    train, test = df.randomSplit([0.8, 0.2], seed=42)
    pipeline = Pipeline(stages=indexers + encoders + [assembler, model])
    
    print("Training GBTClassifier... This will significantly improve accuracy.")
    fitted = pipeline.fit(train)
    predictions = fitted.transform(test)
    
    auc = BinaryClassificationEvaluator(
        labelCol="batting_team_won",
        rawPredictionCol="rawPrediction",
        metricName="areaUnderROC",
    ).evaluate(predictions)
    
    # We evaluate Accuracy as well manually
    accuracy = predictions.filter(predictions.batting_team_won == predictions.prediction).count() / float(predictions.count())
    
    print(f"Win model AUC: {auc:.4f}")
    print(f"Win model Accuracy: {accuracy*100:.2f}%")
    fitted.write().overwrite().save(args.model_output)
    spark.stop()


if __name__ == "__main__":
    main()
