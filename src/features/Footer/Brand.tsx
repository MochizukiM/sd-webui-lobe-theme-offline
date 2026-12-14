import { Logo } from '@lobehub/ui';
import { createStyles } from 'antd-style';
import { memo } from 'react';
import { Flexbox } from 'react-layout-kit';

import { OFFICIAL_SITE } from '@/const/url';

import Follow from './Follow';

export const COPYRIGHT = `© 2023-${new Date().getFullYear()} LobeHub, LLC`;

const useStyles = createStyles(({ css, token }) => {
  return {
    container: css`
      font-size: 14px;
    `,
    description: css`
      color: ${token.colorTextDescription};
    `,
    logo: css`
      display: flex;
      flex: none;
      align-items: center;
      color: inherit !important;
    `,
    status: css`
      color-scheme: none;
      background: transparent;
      border: none !important;
    `,
  };
});

const Brand = memo(() => {
  const { styles } = useStyles();

  return (
    <Flexbox className={styles.container} gap={16}>
      <a className={styles.logo} href={OFFICIAL_SITE}>
        <Logo type={'combine'} />
      </a>
      <div>Empowering your AI dreams</div>
      <div className={styles.description}>{COPYRIGHT}</div>
      <Follow />
      {/* 本地化修改：移除指向 status.lobehub.com 的状态徽章 iframe，避免加载时连接作者站点 */}
    </Flexbox>
  );
});

export default Brand;
