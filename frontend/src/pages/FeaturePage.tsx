import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { findFeature } from "../config/features";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { StatusBadge } from "../components/common/StatusBadge";
import { NotFoundPage } from "./NotFoundPage";

export function FeaturePage() {
  const { featureId } = useParams<{ featureId: string }>();
  const { t } = useTranslation();
  const feature = featureId ? findFeature(featureId) : undefined;

  if (!feature) {
    return <NotFoundPage />;
  }

  const title = t(`feature.${feature.id}.title`);

  return (
    <div className="page">
      <div className="page__heading">
        <h2>{title}</h2>
        <p>{t(`feature.${feature.id}.description`)}</p>
      </div>

      <Card
        title={t("states.comingSoonTitle")}
        actions={<StatusBadge tone="planned" label={t("status.planned")} />}
      >
        <EmptyState
          title={t("states.empty")}
          description={t("states.comingSoonBody", { title })}
        />
      </Card>
    </div>
  );
}
