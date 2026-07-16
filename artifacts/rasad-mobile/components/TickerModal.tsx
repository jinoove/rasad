import React, { useState, useMemo } from 'react';
import {
  Modal,
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  TextInput,
  SafeAreaView,
} from 'react-native';
import { Feather } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { useColors } from '@/hooks/useColors';
import { TICKERS } from '@/lib/api';

interface Props {
  visible:  boolean;
  current:  string;
  onSelect: (symbol: string) => void;
  onClose:  () => void;
}

export function TickerModal({ visible, current, onSelect, onClose }: Props) {
  const c               = useColors();
  const [query, setQuery] = useState('');

  const filtered = useMemo(() => {
    if (!query.trim()) return TICKERS;
    const q = query.toLowerCase().trim();
    return TICKERS.filter(
      (t) =>
        t.symbol.toLowerCase().includes(q) ||
        t.name.includes(q) ||
        t.symbol.replace('.SR', '').includes(q),
    );
  }, [query]);

  const handleSelect = (sym: string) => {
    Haptics.selectionAsync();
    onSelect(sym);
    setQuery('');
  };

  const handleClose = () => {
    onClose();
    setQuery('');
  };

  return (
    <Modal
      visible={visible}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={handleClose}
    >
      <SafeAreaView style={[styles.container, { backgroundColor: c.background }]}>
        {/* Header */}
        <View style={[styles.header, { borderBottomColor: c.border }]}>
          <TouchableOpacity
            onPress={handleClose}
            hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
          >
            <Feather name="x" size={20} color={c.mutedForeground} />
          </TouchableOpacity>
          <Text style={[styles.title, { color: c.foreground }]}>اختر السهم</Text>
          <View style={{ width: 20 }} />
        </View>

        {/* Search */}
        <View style={[styles.searchRow, { borderBottomColor: c.border, backgroundColor: c.card }]}>
          <TextInput
            value={query}
            onChangeText={setQuery}
            placeholder="بحث بالرمز أو الاسم..."
            placeholderTextColor={c.mutedForeground}
            style={[styles.searchInput, { color: c.foreground }]}
            autoFocus={visible}
            textAlign="right"
            returnKeyType="search"
          />
          <Feather name="search" size={16} color={c.mutedForeground} />
        </View>

        {/* List */}
        <FlatList
          data={filtered}
          keyExtractor={(item) => item.symbol}
          renderItem={({ item }) => {
            const active = current === item.symbol;
            return (
              <TouchableOpacity
                onPress={() => handleSelect(item.symbol)}
                activeOpacity={0.65}
                style={[
                  styles.row,
                  { borderBottomColor: c.border },
                  active && { backgroundColor: `${c.primary}14` },
                ]}
              >
                {active ? (
                  <Feather name="check" size={14} color={c.primary} />
                ) : (
                  <View style={{ width: 14 }} />
                )}
                <Text style={[styles.rowName, { color: c.foreground }]} numberOfLines={1}>
                  {item.name}
                </Text>
                <Text style={[styles.rowSymbol, { color: active ? c.primary : c.mutedForeground }]}>
                  {item.symbol.replace('.SR', '')}
                </Text>
              </TouchableOpacity>
            );
          }}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
          ListEmptyComponent={
            <View style={styles.empty}>
              <Feather name="search" size={28} color={c.mutedForeground} />
              <Text style={[styles.emptyText, { color: c.mutedForeground }]}>لا نتائج</Text>
            </View>
          }
        />
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    flexDirection:   'row',
    justifyContent:  'space-between',
    alignItems:      'center',
    paddingHorizontal: 16,
    paddingVertical:   14,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  title: {
    fontSize:   16,
    fontFamily: 'Inter_600SemiBold',
  },
  searchRow: {
    flexDirection:   'row',
    alignItems:      'center',
    paddingHorizontal: 14,
    paddingVertical:   10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    gap: 10,
  },
  searchInput: {
    flex:       1,
    fontSize:   15,
    fontFamily: 'Inter_400Regular',
    paddingVertical: 2,
  },
  row: {
    flexDirection:   'row',
    alignItems:      'center',
    paddingHorizontal: 16,
    paddingVertical:   13,
    borderBottomWidth: StyleSheet.hairlineWidth,
    gap: 10,
  },
  rowName: {
    flex:       1,
    fontSize:   14,
    fontFamily: 'Inter_400Regular',
    textAlign:  'right',
  },
  rowSymbol: {
    fontSize:   13,
    fontFamily: 'Inter_700Bold',
    minWidth:   36,
    textAlign:  'right',
  },
  empty: {
    alignItems: 'center',
    paddingTop: 60,
    gap:        12,
  },
  emptyText: {
    fontSize:   14,
    fontFamily: 'Inter_400Regular',
  },
});
